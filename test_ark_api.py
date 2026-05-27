"""
测试火山引擎 Ark API 的文字和生图能力
API Key: ark-1ad7a265-6c2c-4bd6-aa55-07a15aa5c665-8bf3f
"""

import base64
import json
import os
import sys
from pathlib import Path

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from openai import OpenAI

API_KEY = "ark-1ad7a265-6c2c-4bd6-aa55-07a15aa5c665-8bf3f"
BASE_URL = "https://ark.cn-beijing.volces.com/api/v3"
SAVE_DIR = Path(__file__).parent / "test_results"
SAVE_DIR.mkdir(exist_ok=True)

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

# ===================== 1. 测试文字对话能力 =====================
TEXT_MODELS = [
    "doubao-seed-2-0-lite-260428",
    "doubao-seed-2-0-mini-260428",
    "doubao-seed-1-8-251228",
    "doubao-1-5-pro-32k-250115",
    "doubao-seed-1-6-flash-250615",
    "doubao-seed-1-6-250615",
    "deepseek-v4-flash-260425",
    "deepseek-v4-pro-260425",
]

IMAGE_MODELS = [
    "doubao-seedream-5-0-260128",
    "doubao-seedream-4-5-251128",
    "doubao-seedream-4-0-250828",
    "doubao-seedream-3-0-t2i-250415",
]


def test_text_chat():
    """测试文字对话能力"""
    print("=" * 60)
    print("【测试 1】文字对话能力")
    print("=" * 60)

    results = []
    working_model = None

    for model in TEXT_MODELS:
        print(f"\n尝试模型: {model}")
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "你是一个有帮助的AI助手，请用中文回答。"},
                    {"role": "user", "content": "请用3句话介绍一下人工智能的发展历程。"},
                ],
                max_tokens=500,
                temperature=0.7,
            )
            answer = response.choices[0].message.content
            usage = response.usage
            result = {
                "model": model,
                "status": "success",
                "answer": answer,
                "usage": {
                    "prompt_tokens": usage.prompt_tokens,
                    "completion_tokens": usage.completion_tokens,
                    "total_tokens": usage.total_tokens,
                },
            }
            results.append(result)
            working_model = model
            print(f"  ✅ 成功！模型: {model}")
            print(f"  回答: {answer[:100]}...")
            print(f"  Token 用量: {usage.total_tokens}")
            break
        except Exception as e:
            result = {"model": model, "status": "failed", "error": str(e)}
            results.append(result)
            print(f"  ❌ 失败: {e}")

    # 如果找到了可用模型，进行多轮对话测试
    if working_model:
        print(f"\n--- 多轮对话测试 (模型: {working_model}) ---")
        try:
            messages = [
                {"role": "system", "content": "你是一个有帮助的AI助手，请用中文回答。"},
                {"role": "user", "content": "请记住这个数字：42"},
            ]
            resp1 = client.chat.completions.create(
                model=working_model, messages=messages, max_tokens=200
            )
            ans1 = resp1.choices[0].message.content
            print(f"  第1轮: {ans1}")

            messages.append({"role": "assistant", "content": ans1})
            messages.append({"role": "user", "content": "我刚才让你记住的数字是什么？"})

            resp2 = client.chat.completions.create(
                model=working_model, messages=messages, max_tokens=200
            )
            ans2 = resp2.choices[0].message.content
            print(f"  第2轮: {ans2}")

            results.append({
                "test": "multi_turn",
                "model": working_model,
                "status": "success",
                "turn1": ans1,
                "turn2": ans2,
            })
        except Exception as e:
            results.append({"test": "multi_turn", "model": working_model, "status": "failed", "error": str(e)})
            print(f"  ❌ 多轮对话失败: {e}")

    # 保存文字测试结果
    text_result_file = SAVE_DIR / "text_chat_result.json"
    with open(text_result_file, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n文字测试结果已保存: {text_result_file}")

    # 同时保存一份可读的纯文本
    txt_file = SAVE_DIR / "text_chat_result.txt"
    with open(txt_file, "w", encoding="utf-8") as f:
        for r in results:
            if r.get("status") == "success" and "answer" in r:
                f.write(f"模型: {r['model']}\n")
                f.write(f"回答:\n{r['answer']}\n")
                f.write(f"Token用量: {r['usage']}\n")
                f.write("-" * 40 + "\n")
            elif r.get("test") == "multi_turn" and r.get("status") == "success":
                f.write(f"\n多轮对话测试 (模型: {r['model']}):\n")
                f.write(f"  第1轮: {r['turn1']}\n")
                f.write(f"  第2轮: {r['turn2']}\n")
                f.write("-" * 40 + "\n")
    print(f"文字测试可读结果已保存: {txt_file}")

    return working_model


def test_image_generation():
    """测试图片生成能力"""
    print("\n" + "=" * 60)
    print("【测试 2】图片生成能力")
    print("=" * 60)

    prompt = "一只可爱的橘猫坐在窗台上，阳光洒在它身上，温暖的色调，高质量摄影"
    results = []
    working_model = None

    for model in IMAGE_MODELS:
        print(f"\n尝试模型: {model}")
        try:
            response = client.images.generate(
                model=model,
                prompt=prompt,
                size="1024x1024",
                n=1,
                response_format="b64_json",
            )
            img_data = response.data[0]
            img_b64 = img_data.b64_json

            # 解码并保存图片
            img_bytes = base64.b64decode(img_b64)
            img_filename = f"generated_{model.replace(':', '_').replace('-', '_')}.png"
            img_path = SAVE_DIR / img_filename
            with open(img_path, "wb") as f:
                f.write(img_bytes)

            result = {
                "model": model,
                "status": "success",
                "prompt": prompt,
                "saved_file": str(img_path),
                "image_size": len(img_bytes),
            }
            results.append(result)
            working_model = model
            print(f"  ✅ 成功！模型: {model}")
            print(f"  图片已保存: {img_path}")
            print(f"  图片大小: {len(img_bytes) / 1024:.1f} KB")
            break
        except Exception as e:
            result = {"model": model, "status": "failed", "error": str(e)}
            results.append(result)
            print(f"  ❌ 失败: {e}")

    # 如果第一种方式失败，尝试用 chat 接口生图
    if not working_model:
        print("\n--- 尝试通过 chat 接口生成图片 ---")
        chat_image_models = [
            "doubao-1-5-pro-256k-250115",
            "doubao-1.5-pro-32k-250115",
        ]
        for model in chat_image_models:
            print(f"  尝试模型: {model}")
            try:
                response = client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "user", "content": prompt},
                    ],
                    max_tokens=1024,
                )
                content = response.choices[0].message.content
                # 检查返回内容是否包含图片
                has_image = False
                if hasattr(response.choices[0].message, "content") and content:
                    # 尝试从内容中提取 base64 图片数据
                    if "data:image" in str(content):
                        has_image = True

                result = {
                    "model": model,
                    "method": "chat_completions",
                    "status": "success",
                    "response_type": "contains_image" if has_image else "text_only",
                    "content_preview": content[:200] if content else None,
                }
                results.append(result)
                print(f"  响应类型: {'含图片' if has_image else '纯文本'}")
                print(f"  内容预览: {content[:100]}...")
            except Exception as e:
                results.append({"model": model, "method": "chat_completions", "status": "failed", "error": str(e)})
                print(f"  ❌ 失败: {e}")

    # 保存图片测试结果
    img_result_file = SAVE_DIR / "image_gen_result.json"
    with open(img_result_file, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n图片测试结果已保存: {img_result_file}")

    return working_model


def test_list_models():
    """尝试列出可用模型"""
    print("\n" + "=" * 60)
    print("【测试 0】列出可用模型")
    print("=" * 60)

    import httpx
    try:
        resp = httpx.get(
            f"{BASE_URL}/models",
            headers={"Authorization": f"Bearer {API_KEY}"},
            timeout=30,
        )
        if resp.status_code == 200:
            data = resp.json()
            model_file = SAVE_DIR / "available_models.json"
            with open(model_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"  ✅ 模型列表已保存: {model_file}")
            if "data" in data:
                for m in data["data"][:20]:
                    print(f"    - {m.get('id', m)}")
        else:
            print(f"  ❌ 状态码: {resp.status_code}")
            print(f"  响应: {resp.text[:200]}")
    except Exception as e:
        print(f"  ❌ 请求失败: {e}")


if __name__ == "__main__":
    print("火山引擎 Ark API 测试")
    print(f"API Key: {API_KEY[:20]}...")
    print(f"结果保存目录: {SAVE_DIR}")
    print()

    # 0. 列出模型
    test_list_models()

    # 1. 测试文字
    text_model = test_text_chat()

    # 2. 测试生图
    img_model = test_image_generation()

    # 汇总
    print("\n" + "=" * 60)
    print("【测试汇总】")
    print("=" * 60)
    print(f"文字对话可用模型: {text_model or '无'}")
    print(f"图片生成可用模型: {img_model or '无'}")
    print(f"所有结果保存在: {SAVE_DIR}")
