"""OpenAI-compatible embedder: validation, disk cache, dimension guard."""
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from skillseco.selector import (OpenAICompatibleEmbedder, TfidfEmbedder,
                                default_embedder)


class EmbedderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cache_dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def make(self, response):
        emb = OpenAICompatibleEmbedder(
            base_url="https://example.invalid/v1", api_key="sk-test",
            model="embed-1", cache_dir=self.cache_dir)
        calls = []

        def fake_request(texts):
            calls.append(list(texts))
            return response(texts) if callable(response) else response

        emb._request = fake_request
        return emb, calls

    def test_index_order_cache_and_no_plaintext(self):
        def response(texts):
            return {"data": [{"index": 1, "embedding": [0.0, 1.0]},
                             {"index": 0, "embedding": [1.0, 0.0]}]}

        emb, calls = self.make(response)
        vecs = emb.embed(["alpha text", "beta text"])
        self.assertEqual(vecs, [[1.0, 0.0], [0.0, 1.0]])
        self.assertEqual(calls, [["alpha text", "beta text"]])
        cache_file = emb.cache_path
        self.assertTrue(cache_file.exists())
        self.assertEqual(cache_file.suffix, ".bin")
        payload = cache_file.read_bytes()
        self.assertTrue(payload.startswith(b"SKILLSECO-EMB1\n"))
        self.assertNotIn(b"alpha text", payload)
        self.assertNotIn(b"beta text", payload)
        self.assertEqual(len(emb._present), 2)
        self.assertTrue(all(len(k) == 64 for k in emb._present))

        # new instance reads the cache and makes no request
        def boom(texts):
            raise AssertionError("cache miss; request should not be sent")

        emb2, calls2 = self.make(boom)
        self.assertEqual(emb2.embed(["alpha text"]), [[1.0, 0.0]])
        self.assertEqual(calls2, [])
        # only the uncached text is requested
        emb3, calls3 = self.make(lambda texts: {
            "data": [{"index": 0, "embedding": [0.5, 0.5]} for _ in texts]})
        vecs3 = emb3.embed(["alpha text", "gamma text"])
        self.assertEqual(calls3, [["gamma text"]])
        self.assertEqual(vecs3, [[1.0, 0.0], [0.5, 0.5]])

    def test_google_style_response_with_omitted_zero_index(self):
        # Google's OpenAI-compatible endpoint omits `index` on item 0
        # (proto3 default), returning e.g. [{embedding}, {index: 1, embedding}].
        def response(texts):
            out = []
            for i, _ in enumerate(texts):
                item = {"embedding": [float(i), 1.0 - float(i)]}
                if i:
                    item["index"] = i
                out.append(item)
            return {"data": out}

        emb, calls = self.make(response)
        self.assertEqual(emb.embed(["a", "b"]), [[0.0, 1.0], [1.0, 0.0]])
        self.assertEqual(len(calls), 1)
        # single-item Google response (no index at all) works too
        emb2, _ = self.make({"data": [{"embedding": [0.25, 0.75]}]})
        self.assertEqual(emb2.embed(["only"]), [[0.25, 0.75]])
        # cache written by the Google-shaped call is reused
        emb3, calls3 = self.make(lambda texts: (_ for _ in ()).throw(
            AssertionError("cache miss")))
        self.assertEqual(emb3.embed(["a"]), [[0.0, 1.0]])
        self.assertEqual(calls3, [])

    def test_retry_honours_retry_after_and_google_retry_info(self):
        emb = OpenAICompatibleEmbedder(
            base_url="https://example.invalid/v1", api_key="sk-test",
            model="embed-1", cache_dir=self.cache_dir)

        def http_error(code, body, headers=None):
            return urllib.error.HTTPError(
                "https://example.invalid/v1/embeddings", code, "err",
                headers or {}, io.BytesIO(body.encode("utf-8")))

        success = io.BytesIO(json.dumps(
            {"data": [{"embedding": [1.0, 2.0]}]}).encode("utf-8"))
        error = http_error(429, "quota", {"Retry-After": "7"})
        with mock.patch("skillseco.selector.urllib.request.urlopen",
                        side_effect=[error, success]) as urlopen, \
                mock.patch("skillseco.selector.time.sleep") as sleep:
            self.assertEqual(emb.embed(["x"]), [[1.0, 2.0]])
        self.assertEqual(urlopen.call_count, 2)
        self.assertEqual(sleep.call_args_list, [mock.call(7.0)])

        retry_info = json.dumps({"error": {
            "code": 429, "details": [{"retryDelay": "3.5s"}]}})
        success2 = io.BytesIO(json.dumps(
            {"data": [{"embedding": [3.0, 4.0]}]}).encode("utf-8"))
        emb2 = OpenAICompatibleEmbedder(
            base_url="https://example.invalid/v1", api_key="sk-test",
            model="embed-2", cache_dir=self.cache_dir)
        with mock.patch("skillseco.selector.urllib.request.urlopen",
                        side_effect=[http_error(429, retry_info), success2]), \
                mock.patch("skillseco.selector.time.sleep") as sleep2:
            self.assertEqual(emb2.embed(["x"]), [[3.0, 4.0]])
        self.assertEqual(sleep2.call_args_list, [mock.call(3.5)])

        # A daily quota asks for hours; fail fast rather than hang the CLI.
        emb3 = OpenAICompatibleEmbedder(
            base_url="https://example.invalid/v1", api_key="sk-test",
            model="embed-3", cache_dir=self.cache_dir)
        far = json.dumps({"error": {
            "code": 429, "details": [{"retryDelay": "3600s"}]}})
        with mock.patch("skillseco.selector.urllib.request.urlopen",
                        side_effect=http_error(429, far)) as urlopen3, \
                mock.patch("skillseco.selector.time.sleep") as sleep3:
            with self.assertRaisesRegex(RuntimeError, "HTTP 429"):
                emb3.embed(["x"])
        self.assertEqual(urlopen3.call_count, 1)
        sleep3.assert_not_called()

    def test_invalid_responses_raise(self):
        bad = [
            {},
            {"data": "nope"},
            {"data": [{"index": 0, "embedding": [1.0]}]},  # count mismatch
            {"data": [{"index": 0}, {"index": 1, "embedding": [1.0]}]},
            {"data": [{"index": 0, "embedding": [True]},
                      {"index": 1, "embedding": [1.0]}]},
            {"data": [{"index": 0, "embedding": []},
                      {"index": 1, "embedding": [1.0]}]},
            {"data": [{"index": 5, "embedding": [1.0]},
                      {"index": 1, "embedding": [1.0]}]},
            {"data": [{"index": 0, "embedding": [1.0]},
                      {"index": 0, "embedding": [1.0]}]},
            {"data": [{"index": 0, "embedding": [1.0, 2.0]},
                      {"index": 1, "embedding": [1.0]}]},
            # bool is not a valid index (True == 1 must not slip through)
            {"data": [{"index": False, "embedding": [1.0]},
                      {"index": 1, "embedding": [1.0]}]},
            # omitted index resolves positionally -> collides with explicit 1
            {"data": [{"index": 1, "embedding": [1.0]},
                      {"embedding": [1.0]}]},
            # omitted index at position 0 collides with explicit 0 later
            {"data": [{"embedding": [1.0]},
                      {"index": 0, "embedding": [1.0]}]},
        ]
        for i, response in enumerate(bad):
            with self.subTest(i=i):
                emb, _ = self.make(response)
                with self.assertRaisesRegex(RuntimeError, "embedding response invalid"):
                    emb.embed(["one", "two"])

    def test_env_tunables_batch_size_and_timeout(self):
        env = {"SKILLSECO_EMBEDDING_BASE_URL": "https://example.invalid/v1",
               "SKILLSECO_EMBEDDING_MODEL": "embed-1",
               "SKILLSECO_EMBEDDING_API_KEY": "sk-test",
               "SKILLSECO_EMBEDDING_BATCH_SIZE": "2",
               "SKILLSECO_EMBEDDING_TIMEOUT": "45"}
        with mock.patch.dict(os.environ, env):
            emb = OpenAICompatibleEmbedder(cache_dir=self.cache_dir)
            self.assertEqual((emb.batch_size, emb.timeout), (2, 45.0))
            calls = []
            counter = [0]

            def fake_request(texts):
                calls.append(list(texts))
                out = []
                for i, _ in enumerate(texts):
                    counter[0] += 1
                    out.append({"embedding": [float(counter[0]), 0.0]})
                return {"data": out}

            emb._request = fake_request
            vecs = emb.embed(["a", "b", "c", "d", "e"])
            self.assertEqual([len(c) for c in calls], [2, 2, 1])
            self.assertEqual(len(vecs), 5)
        # defaults without the tunables
        env2 = {"SKILLSECO_EMBEDDING_BASE_URL": "https://example.invalid/v1",
                "SKILLSECO_EMBEDDING_MODEL": "embed-2",
                "SKILLSECO_EMBEDDING_API_KEY": "",
                "SKILLSECO_EMBEDDING_BATCH_SIZE": "",
                "SKILLSECO_EMBEDDING_TIMEOUT": ""}
        with mock.patch.dict(os.environ, env2):
            emb2 = OpenAICompatibleEmbedder(cache_dir=self.cache_dir)
            self.assertEqual((emb2.batch_size, emb2.timeout), (32, 60.0))
        for bad in ({"SKILLSECO_EMBEDDING_BATCH_SIZE": "0"},
                    {"SKILLSECO_EMBEDDING_BATCH_SIZE": "abc"},
                    {"SKILLSECO_EMBEDDING_TIMEOUT": "-1"}):
            with mock.patch.dict(os.environ, {**env, **bad}):
                with self.assertRaisesRegex(ValueError, "SKILLSECO_EMBEDDING_"):
                    OpenAICompatibleEmbedder(cache_dir=self.cache_dir)

    def test_partial_warmup_is_persisted_batch_by_batch(self):
        env = {"SKILLSECO_EMBEDDING_BASE_URL": "https://example.invalid/v1",
               "SKILLSECO_EMBEDDING_MODEL": "embed-1",
               "SKILLSECO_EMBEDDING_API_KEY": "sk-test",
               "SKILLSECO_EMBEDDING_BATCH_SIZE": "2"}
        with mock.patch.dict(os.environ, env):
            emb = OpenAICompatibleEmbedder(cache_dir=self.cache_dir)
        calls = []

        def flaky(texts):
            calls.append(list(texts))
            if len(calls) == 2:
                raise RuntimeError("embedding request failed: HTTP 429")
            return {"data": [{"embedding": [float(i), 1.0]}
                             for i, _ in enumerate(texts)]}

        emb._request = flaky
        with self.assertRaisesRegex(RuntimeError, "HTTP 429"):
            emb.embed(["a", "b", "c", "d"])
        self.assertEqual(emb.cache_path.exists(), True)
        self.assertEqual(len(emb._present), 2)
        self.assertTrue(emb._has(emb._key("a")))
        self.assertTrue(emb._has(emb._key("b")))
        self.assertFalse(emb._has(emb._key("c")))

        # A fresh instance resumes with only the remaining inputs.
        with mock.patch.dict(os.environ, env):
            emb2 = OpenAICompatibleEmbedder(cache_dir=self.cache_dir)
        calls2 = []

        def resume(texts):
            calls2.append(list(texts))
            return {"data": [{"embedding": [0.0, float(i)]}
                             for i, _ in enumerate(texts)]}

        emb2._request = resume
        out = emb2.embed(["a", "b", "c", "d"])
        self.assertEqual(calls2, [["c", "d"]])
        self.assertEqual(len(out), 4)

    def test_dimension_change_against_cache_raises_clear_error(self):
        emb, _ = self.make({"data": [{"index": 0, "embedding": [1.0, 0.0]}]})
        self.assertEqual(emb.embed(["a"]), [[1.0, 0.0]])
        emb2, _ = self.make({"data": [{"index": 0, "embedding": [1.0, 0.0, 0.0]}]})
        with self.assertRaisesRegex(RuntimeError, "dimension changed"):
            emb2.embed(["b"])

    def test_corrupt_cache_file_is_ignored(self):
        emb, _ = self.make({"data": [{"index": 0, "embedding": [1.0, 0.0]}]})
        emb.cache_path.parent.mkdir(parents=True, exist_ok=True)
        emb.cache_path.write_text("{not json", encoding="utf-8")
        emb2, calls = self.make({"data": [{"index": 0, "embedding": [0.0, 1.0]}]})
        self.assertEqual(emb2.embed(["a"]), [[0.0, 1.0]])
        self.assertEqual(calls, [["a"]])

    def test_binary_cache_preserves_exact_float64(self):
        values = [0.1 + 0.2, 1.0 / 3.0, 1e-300, -2.2250738585072014e-308,
                  1.7976931348623157e308]
        emb, _ = self.make({"data": [{"index": 0, "embedding": values}]})
        self.assertEqual(emb.embed(["x"]), [values])
        emb2, calls = self.make(lambda texts: (_ for _ in ()).throw(
            AssertionError("cache miss")))
        self.assertEqual(emb2.embed(["x"]), [values])
        self.assertEqual(calls, [])

    def test_legacy_json_cache_migrates_to_binary(self):
        emb = OpenAICompatibleEmbedder(
            base_url="https://example.invalid/v1", api_key="sk-test",
            model="embed-1", cache_dir=self.cache_dir)
        emb.legacy_cache_path.parent.mkdir(parents=True, exist_ok=True)
        key = emb._key("alpha text")
        emb.legacy_cache_path.write_text(json.dumps({
            "base_url": "https://example.invalid/v1", "model": "embed-1",
            "vectors": {key: [1.0, 0.0], "bogus": "ignored"},
        }), encoding="utf-8")
        emb2, calls = self.make(lambda texts: (_ for _ in ()).throw(
            AssertionError("cache miss")))
        self.assertEqual(emb2.embed(["alpha text"]), [[1.0, 0.0]])
        self.assertEqual(calls, [])
        self.assertTrue(emb2.cache_path.exists())
        self.assertFalse(emb2.legacy_cache_path.exists())
        self.assertNotIn(b"alpha text", emb2.cache_path.read_bytes())

    def test_cosine_dimension_mismatch(self):
        with self.assertRaisesRegex(ValueError, "dimension mismatch"):
            OpenAICompatibleEmbedder.cosine([1.0], [1.0, 2.0])

    def test_dense_embedder_declares_calibrated_thresholds(self):
        emb = OpenAICompatibleEmbedder(
            base_url="https://example.invalid/v1", api_key="sk-test",
            model="embed-1", cache_dir=self.cache_dir)
        self.assertTrue(emb.center_embeddings)
        self.assertEqual(emb.relevance_floor, 0.20)
        self.assertEqual((emb.niche_adjacent, emb.niche_overlap,
                          emb.substitute_min), (0.40, 0.60, 0.25))

    def test_missing_config_raises_and_default_fallback(self):
        env = {"SKILLSECO_EMBEDDING_BASE_URL": "",
               "SKILLSECO_EMBEDDING_MODEL": "",
               "SKILLSECO_EMBEDDING_API_KEY": ""}
        with mock.patch.dict(os.environ, env):
            with self.assertRaisesRegex(ValueError, "embedding endpoint not configured"):
                OpenAICompatibleEmbedder()
            self.assertIsInstance(default_embedder(), TfidfEmbedder)
            self.assertIsInstance(default_embedder("tfidf"), TfidfEmbedder)
        with mock.patch.dict(os.environ, {
                "SKILLSECO_EMBEDDING_BASE_URL": "https://example.invalid/v1",
                "SKILLSECO_EMBEDDING_MODEL": "embed-1",
                "SKILLSECO_EMBEDDING_API_KEY": ""}):
            self.assertIsInstance(default_embedder(), OpenAICompatibleEmbedder)


if __name__ == "__main__":
    unittest.main()
