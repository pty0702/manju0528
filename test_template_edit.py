"""测试成本配置图 AI 编辑"""
import sys, os, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import httpx
from openai import OpenAI

API_KEY = "ark-1ad7a265-6c2c-4bd6-aa55-07a15aa5c665-8bf3f"
BASE_URL = "https://ark.cn-beijing.volces.com/api/v3"

client = OpenAI(
    api_key=API_KEY,
    base_url=BASE_URL,
    http_client=httpx.Client(trust_env=False, timeout=120),
)

# 用空模板图
template_img = os.path.join(os.path.dirname(__file__), "65f994c2e6596b16eecce3f496c1ad81.png")
if not os.path.exists(template_img):
    print(f"模板图不存在: {template_img}")
    sys.exit(1)

with open(template_img, "rb") as f:
    img_b64 = base64.b64encode(f.read()).decode()

print(f"模板图大小: {len(img_b64)} chars base64")

# 测试用的副名和集数信息
sub_name = "失忆老公当我员工"
episode_count = 14
total_min = 20

prompt = f"""请在原图表格的空白处自然补充文字，只做排版级图片编辑，不改变纸张、印章、签名、表格线和原有文字风格。

需要补充的位置：
1. "微短剧名称"这一列第1行空白处，填写：{sub_name}
2. "集数和总时长"这一列第1行，补全为：{episode_count}集，共{total_min}分钟

编辑要求：
- 文字必须和原照片中的黑色宋体/仿宋打印字风格一致。
- 字号、字重、字间距、行距要和表格内原有文字一致。
- 文字颜色使用原图中打印文字的黑灰色，不要纯黑过重。
- 保持轻微拍照透视、纸张纹理、噪点、模糊程度一致。
- 新增文字要像原本打印在纸上一样，不能像后期贴上去。
- 不要改变印章、签字、日期、公司名称和正文内容。
- 不要修复、锐化或美化整张图片。
- 保持原图纸张质感、光照、阴影和轻微倾斜感。"""

# ── 方案1: images.edit (标准 OpenAI 图编辑接口) ──
print("\n=== 方案1: images.edit ===")
try:
    with open(template_img, "rb") as f:
        resp = client.images.edit(
            model="doubao-seedream-5-0-260128",
            image=f,
            prompt=prompt,
            n=1,
            response_format="b64_json",
        )
    img_data = base64.b64decode(resp.data[0].b64_json)
    out = os.path.join(os.path.dirname(__file__), "test_template_edit_v1.png")
    with open(out, "wb") as f:
        f.write(img_data)
    print(f"成功! 保存到: {out} ({len(img_data)//1024}KB)")
except Exception as e:
    print(f"失败: {type(e).__name__}: {e}")

# ── 方案2: chat completions with vision + image output ──
print("\n=== 方案2: chat completions (vision) ===")
VISION_MODELS = [
    "doubao-seed-1-6-250615",
    "doubao-1-5-pro-32k-250115",
    "doubao-seed-2-0-lite-260428",
]
for model in VISION_MODELS:
    print(f"\n尝试模型: {model}")
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}},
                        {"type": "text", "text": prompt},
                    ],
                }
            ],
            max_tokens=4096,
        )
        answer = resp.choices[0].message.content
        msg = resp.choices[0].message

        # 检查是否有图片内容返回
        has_img = False
        if hasattr(msg, "refusal") and msg.refusal:
            print(f"  被拒绝: {msg.refusal}")
            continue

        # 有些模型会返回多模态内容
        if hasattr(msg, "content") and isinstance(msg.content, list):
            for part in msg.content:
                if hasattr(part, "type") and part.type == "image_url":
                    has_img = True
                    img_url = part.image_url.url
                    if img_url.startswith("data:"):
                        img_data = base64.b64decode(img_url.split(",", 1)[1])
                    else:
                        import requests
                        img_data = requests.get(img_url, timeout=30).content
                    out = os.path.join(os.path.dirname(__file__), f"test_template_edit_v2_{model.replace(':','_')}.png")
                    with open(out, "wb") as f:
                        f.write(img_data)
                    print(f"  成功(多模态)! 保存到: {out}")

        if not has_img:
            print(f"  返回文本({len(answer)}字): {answer[:200]}...")

    except Exception as e:
        print(f"  失败: {type(e).__name__}: {e}")
