#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
embed.py — 可插拔向量化引擎
- preferred: openKylin AI SDK 端侧 embedding（libkylin-coreai-embedding-dev，仅 x86/arm）
- fallback: 轻量 char-ngram hashing 向量（零系统依赖，openKylin 未装 SDK 时自动降级）

引擎选择由 main.py 按 config 的 preferred / 可用性决定。
"""
import ctypes
import os
import struct

from textutil import ngram_hash, tokenize

DIM = 256


# ------------------------------------------------------------------
# openKylin AI SDK 原生端侧引擎（路线①，需已安装 AI 子系统 + embedding 模型）
# 依据真机头文件 /usr/include/kylin-ai/coreai/embedding/embedding.h 实现：
#   text_embedding_create/init_session · get_model_list · init_model ·
#   text_embedding(同步) → embedding_result_get_vector_data/length/error
# 模型未下载或 AI 子系统不可用时 availability=False，调用方降级 lightweight。
# ------------------------------------------------------------------
class AISDKEmbedder:
    NAME = "openkylin-aisdk"
    NEEDS_SYSTEM_PKG = True

    def __init__(self, lib_name="libkysdk-coreai-embedding.so"):
        self._lib = None
        self._session = None
        self._model_name = None
        self.dim = 0
        try:
            lib = ctypes.CDLL(lib_name)
            # 函数签名（依据真机验证：ensemble-embd_gte-base_uint8-text, dim=768）
            lib.text_embedding_create_session.restype = ctypes.c_void_p
            lib.text_embedding_create_session.argtypes = []
            lib.text_embedding_init_session.restype = ctypes.c_int
            lib.text_embedding_init_session.argtypes = [ctypes.c_void_p]
            lib.text_embedding_get_model_list.restype = ctypes.c_void_p
            lib.text_embedding_get_model_list.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
            lib.embedding_model_list_get_count.restype = ctypes.c_int
            lib.embedding_model_list_get_count.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
            lib.embedding_model_list_get_model.restype = ctypes.c_void_p
            lib.embedding_model_list_get_model.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(ctypes.c_int)]
            lib.embedding_model_info_get_model_name.restype = ctypes.c_char_p
            lib.embedding_model_info_get_model_name.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
            lib.embedding_model_info_get_model_dim.restype = ctypes.c_int
            lib.embedding_model_info_get_model_dim.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
            lib.text_embedding_init_model.restype = ctypes.c_int
            lib.text_embedding_init_model.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
            # 同步向量化：rc=1 表示成功（真机实测），不是 0
            lib.text_embedding.restype = ctypes.c_int
            lib.text_embedding.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.POINTER(ctypes.c_void_p)]
            lib.embedding_result_get_vector_length.restype = ctypes.c_int
            lib.embedding_result_get_vector_length.argtypes = [ctypes.c_void_p]
            lib.embedding_result_get_vector_data.restype = ctypes.POINTER(ctypes.c_float)
            lib.embedding_result_get_vector_data.argtypes = [ctypes.c_void_p]
            lib.embedding_result_destroy.restype = None
            lib.embedding_result_destroy.argtypes = [ctypes.POINTER(ctypes.c_void_p)]

            self._lib = lib
            self._session = lib.text_embedding_create_session()
            rc = lib.text_embedding_init_session(ctypes.c_void_p(self._session))
            if rc != 0:
                raise RuntimeError(f"init_session rc={rc}（AI 子系统未就绪或模型未下载）")
            # 枚举模型，取第一个可用模型并加载
            err = ctypes.c_int(0)
            ml = lib.text_embedding_get_model_list(ctypes.c_void_p(self._session), ctypes.byref(err))
            count = lib.embedding_model_list_get_count(ctypes.c_void_p(ml), ctypes.byref(err))
            if count < 1:
                raise RuntimeError("无可用端侧 embedding 模型，请用 kylin-ai-model-manager 下载「文本检索」模型")
            mi = lib.embedding_model_list_get_model(ctypes.c_void_p(ml), 0, ctypes.byref(err))
            name_p = lib.embedding_model_info_get_model_name(ctypes.c_void_p(mi), ctypes.byref(err))
            self._model_name = ctypes.string_at(name_p).decode("utf-8", "replace")
            self.dim = lib.embedding_model_info_get_model_dim(ctypes.c_void_p(mi), ctypes.byref(err))
            rc = lib.text_embedding_init_model(ctypes.c_void_p(self._session),
                                               self._model_name.encode("utf-8"))
            if rc != 0:
                raise RuntimeError(f"init_model rc={rc}")
        except Exception as e:  # noqa
            self._lib = None
            self._session = None
            self._err = str(e)

    @property
    def available(self):
        return self._lib is not None and self._session is not None

    def embed(self, text):
        """同步向量化单条文本 -> list[float]（原生端侧，已 L2 归一化）。"""
        if not self.available:
            raise RuntimeError("openKylin AI SDK 不可用（需 AI 子系统 + 已下载 embedding 模型）")
        result = ctypes.c_void_p(0)
        buf = text.encode("utf-8")
        rc = self._lib.text_embedding(ctypes.c_void_p(self._session), buf, ctypes.byref(result))
        if rc < 1 or not result.value:
            raise RuntimeError(f"text_embedding rc={rc}（AI 子系统未就绪）")
        try:
            length = self._lib.embedding_result_get_vector_length(ctypes.c_void_p(result.value))
            data = self._lib.embedding_result_get_vector_data(ctypes.c_void_p(result.value))
            vec = [float(data[i]) for i in range(length)]
            # 原生模型已归一化，这里再做一次防御
            norm = sum(v * v for v in vec) ** 0.5
            return [v / norm for v in vec] if norm > 0 else vec
        finally:
            self._lib.embedding_result_destroy(ctypes.byref(result))


# ------------------------------------------------------------------
# 本地 ONNX 语义向量引擎（替代路线①的增强：不依赖 AI 子系统模型）
# 使用开源中文 embedding 模型 BGE-small-zh-v1.5（ONNX），真实语义向量(512维)、
# 设备本地运行、不上云。需 onnxruntime + 已下载模型文件（见 scripts/fetch_model.py）。
# 未装 onnxruntime 或模型缺失时 available=False，由调用方降级 lightweight。
# ------------------------------------------------------------------
class LocalONNXEmbedder:
    NAME = "local-onnx"
    NEEDS_SYSTEM_PKG = True

    def __init__(self, model_dir, dim=512, max_seq=512):
        self._err = ""
        self.dim = dim
        try:
            import os
            import re
            import json
            import onnxruntime

            model_path = os.path.join(model_dir, "model.onnx")
            tok_path = os.path.join(model_dir, "tokenizer.json")
            if not os.path.exists(model_path):
                raise RuntimeError("未找到模型 model.onnx，请先运行 scripts/fetch_model.py 下载到 models/")
            self._sess = onnxruntime.InferenceSession(
                model_path, providers=["CPUExecutionProvider"])
            self._inames = [i.name for i in self._sess.get_inputs()]
            self._outname = self._sess.get_outputs()[0].name
            self.dim = dim
            # 从 tokenizer.json 提取 vocab（WordPiece：token -> id）
            with open(tok_path, "r", encoding="utf-8") as f:
                tok_cfg = json.load(f)
            self._vocab = tok_cfg.get("model", {}).get("vocab", {})
            if not self._vocab:
                raise RuntimeError("tokenizer.json 无 vocab")
            self._cls = self._vocab.get("[CLS]", 101)
            self._sep = self._vocab.get("[SEP]", 102)
            self._unk = self._vocab.get("[UNK]", 100)
            self._max_seq = max_seq
            # 基础清洗：小写 + 归一化空白
            self._wsplit = re.compile(r"[\s，。！？；、：“”‘’（）\[\]【】,.!?;:()]+")
            self._mpat = re.compile(r"^##")
            self._maxw = max(len(w) for w in self._vocab if not w.startswith("##"))
        except Exception as e:  # noqa
            self._sess = None
            self._err = str(e)

    @property
    def available(self):
        return getattr(self, "_sess", None) is not None

    def _wordpiece(self, word):
        """贪心最长匹配 WordPiece（BGE/BERT 风格），未知子词用 ## 前缀回退。"""
        if not word:
            return []
        toks = []
        w = word
        while w:
            if w in self._vocab:
                toks.append(w)
                break
            hit = False
            for i in range(len(w), 1, -1):
                sub = w[:i]
                if sub in self._vocab and (len(toks) > 0 or not sub.startswith("##")):
                    toks.append(sub)
                    w = w[i:]
                    hit = True
                    break
            if not hit:
                toks.append(self._unk)
                break
            if w and not w.startswith("##"):
                w = "##" + w
        return toks

    def embed(self, text):
        if not self.available:
            raise RuntimeError("本地 ONNX 向量引擎不可用（需 onnxruntime + 已下载 BGE 模型）")
        ids = [self._cls]
        for part in self._wsplit.split(text.lower()):
            part = part.strip()
            if not part or not part.isalnum() and not any("\u4e00" <= ch <= "\u9fff" for ch in part):
                continue
            for w in re.findall(r"\w+|[^\w\s]+", part):
                for s in self._wordpiece(w):
                    ids.append(s)
                    if len(ids) >= self._max_seq - 1:
                        break
                if len(ids) >= self._max_seq - 1:
                    break
            if len(ids) >= self._max_seq - 1:
                break
        ids = ids[: self._max_seq - 1] + [self._sep]
        length = len(ids)
        mask = [1] * length + [0] * (self._max_seq - length)
        ids = ids + [0] * (self._max_seq - length)
        types = [0] * self._max_seq
        feeds = {}
        for name in self._inames:
            if name in ("input_ids", "input_ids:0"):
                feeds[name] = [ids]
            elif name in ("attention_mask", "attention_mask:0"):
                feeds[name] = [mask]
            elif name in ("token_type_ids", "token_type_ids:0"):
                feeds[name] = [types]
        out = self._sess.run([self._outname], feeds)[0]
        if out.ndim == 3:
            # 取 [CLS]（位置 0）向量
            vec = out[0, 0].tolist()
        else:
            vec = out[0].tolist()
        vec = vec[: self.dim]
        norm = sum(v * v for v in vec) ** 0.5
        return [v / norm for v in vec] if norm > 0 else vec


# ------------------------------------------------------------------
# 轻量降级引擎（路线②，零依赖，openKylin 未装 SDK 时默认走这里）
# ------------------------------------------------------------------
class LightweightEmbedder:
    NAME = "lightweight"
    NEEDS_SYSTEM_PKG = False

    def __init__(self, dim=DIM):
        self.dim = dim

    @property
    def available(self):
        return True

    def embed(self, text):
        vec = [0.0] * self.dim
        toks = tokenize(text)
        for t in toks:
            idx = ngram_hash(t, self.dim)
            vec[idx] += 1.0
        # L2 归一化
        norm = sum(x * x for x in vec) ** 0.5
        if norm > 0:
            vec = [x / norm for x in vec]
        return vec


def build_embedder(cfg, prefer_native=True):
    """按 config 选择引擎：AI SDK 原生 > 本地 ONNX 语义 > 轻量降级。返回 (engine, used_name)。"""
    eng_cfg = cfg["engines"]["embedding"]
    if prefer_native:
        native = AISDKEmbedder()
        if native.available:
            return native, native.NAME
    onnx_cfg = eng_cfg.get("local-onnx", {})
    if onnx_cfg:
        model_dir = onnx_cfg.get("model_dir", "")
        if model_dir and os.path.isdir(model_dir):
            local = LocalONNXEmbedder(model_dir, dim=onnx_cfg.get("dimension", 512))
            if local.available:
                return local, local.NAME
    return LightweightEmbedder(), LightweightEmbedder.NAME


def cosine(a, b):
    return sum(x * y for x, y in zip(a, b))
