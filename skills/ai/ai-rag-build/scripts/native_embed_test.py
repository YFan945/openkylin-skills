#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""native_embed_test.py — 真机验证 openKylin AI SDK 原生端侧向量化（ctypes 真实解析）"""
import ctypes, sys

LIB = ctypes.CDLL("libkysdk-coreai-embedding.so")

def main():
    create = LIB.text_embedding_create_session
    create.restype = ctypes.c_void_p
    sess = create()
    print("session ptr:", hex(sess or 0))

    init = LIB.text_embedding_init_session
    rc = init(ctypes.c_void_p(sess))
    print("init_session rc:", rc)

    # 模型列表
    err = ctypes.c_int(0)
    ml = LIB.text_embedding_get_model_list(ctypes.c_void_p(sess), ctypes.byref(err))
    count = LIB.embedding_model_list_get_count(ctypes.c_void_p(ml), ctypes.byref(err))
    print("model count:", count, "err:", err.value)

    models = []
    for i in range(count):
        mi = LIB.embedding_model_list_get_model(ctypes.c_void_p(ml), i, ctypes.byref(err))
        name = ctypes.string_at(LIB.embedding_model_info_get_model_name(ctypes.c_void_p(mi), ctypes.byref(err))).decode("utf-8", "replace")
        dim = LIB.embedding_model_info_get_model_dim(ctypes.c_void_p(mi), ctypes.byref(err))
        models.append((name, dim))
        print(f"  model[{i}] name={name} dim={dim}")
    if not models:
        print("!! 无可用端侧模型，AI 子系统可能未下载模型")
        return 1

    model_name = models[0][0]
    rc = LIB.text_embedding_init_model(ctypes.c_void_p(sess), model_name.encode("utf-8"))
    print("init_model rc:", rc, "(用模型:", model_name, ")")

    # 同步向量化
    emb = LIB.text_embedding
    emb.restype = ctypes.c_int  # C API 返回 int rc，0=成功；不要用 c_bool（0 会被当成 False）
    emb.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.POINTER(ctypes.c_void_p)]
    LIB.embedding_result_get_vector_length.restype = ctypes.c_int
    LIB.embedding_result_get_vector_length.argtypes = [ctypes.c_void_p]
    LIB.embedding_result_get_vector_data.restype = ctypes.POINTER(ctypes.c_float)
    LIB.embedding_result_get_vector_data.argtypes = [ctypes.c_void_p]
    result = ctypes.c_void_p(0)
    text = "openKylin 文档智能分块与向量化检索问答"
    rc = emb(ctypes.c_void_p(sess), text.encode("utf-8"), ctypes.byref(result))
    print("text_embedding rc:", rc, "result:", hex(result.value or 0))

    if not result.value:
        # 尝试启用内部事件循环后再来一次
        LIB.text_embedding_enable_internal_event_loop(ctypes.c_void_p(sess), True)
        rc = emb(ctypes.c_void_p(sess), text.encode("utf-8"), ctypes.byref(result))
        print("retry after enable_loop rc:", rc, "result:", hex(result.value or 0))

    if not result.value:
        print("!! 向量化失败（无 result）")
        return 2

    length = LIB.embedding_result_get_vector_length(ctypes.c_void_p(result.value))
    data = LIB.embedding_result_get_vector_data(ctypes.c_void_p(result.value))
    vec = [data[i] for i in range(length)]
    print("vector length:", length)
    print("vector[0:8]:", [round(v, 4) for v in vec[:8]])
    norm = sum(v*v for v in vec) ** 0.5
    print("L2 norm:", round(norm, 4))
    LIB.embedding_result_destroy(ctypes.byref(result))

    # 维度一致性
    print("dim 一致性:", "OK" if length == models[0][1] else f"不一致({length} vs {models[0][1]})")
    LIB.text_embedding_destroy_session(ctypes.byref(ctypes.c_void_p(sess)))
    print("原生端侧向量化验证成功 [OK]")
    return 0

if __name__ == "__main__":
    sys.exit(main())
