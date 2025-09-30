import json
import os
import time
import random
from gtts import gTTS
from gtts.tts import gTTSError
from pydub import AudioSegment
from requests.exceptions import ConnectTimeout, ReadTimeout, ConnectionError

# --------------------------
# FFmpeg 路径配置
# --------------------------
AudioSegment.converter = r"D:\develop\ffmpeg-8.0-essentials_build\bin\ffmpeg.exe"
AudioSegment.ffprobe = r"D:\develop\ffmpeg-8.0-essentials_build\bin\ffprobe.exe"

# --------------------------
# JSON 路径
# --------------------------
json_path = r"..\..\resource\words_data.json"

# --------------------------
# 输出基础路径
# --------------------------
base_dir = r"..\..\resource\高中英语单词"
os.makedirs(base_dir, exist_ok=True)

# --------------------------
# 读取 JSON 数据
# --------------------------
with open(json_path, "r", encoding="utf-8-sig") as f:
    words_data = json.load(f)


# --------------------------
# 带重试的 TTS 函数
# --------------------------
def tts_with_retry(text, output_path, lang="en", tld="com", max_retries=3, timeout=10):
    """
    使用 gTTS 生成语音，带重试机制
    :param text: 要转换的文本
    :param output_path: 保存路径
    :param lang: 语言
    :param tld: 域名（com=美式）
    :param max_retries: 最大重试次数
    :param timeout: 请求超时时间
    :return: 是否成功
    """
    for attempt in range(1, max_retries + 1):
        try:
            print(f"🔊 正在生成 '{text}' (第 {attempt} 次尝试)...")
            tts = gTTS(text=text, lang=lang, tld=tld, timeout=timeout)
            tts.save(output_path)

            # 验证文件是否生成且非空
            if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                time.sleep(0.5)  # 避免请求过快
                return True
            else:
                print(f"❌ 生成失败：文件为空或未生成 ({output_path})")

        except (gTTSError, ConnectTimeout, ReadTimeout, ConnectionError) as e:
            wait = 2 ** attempt + random.uniform(0, 1)  # 指数退避 + 随机抖动
            print(f"⚠️  第 {attempt} 次失败: {type(e).__name__}: {e}")
            if attempt < max_retries:
                print(f"⏳ {wait:.2f}s 后重试...")
                time.sleep(wait)
            else:
                print(f"❌ '{text}' 达到最大重试次数，跳过。")

        except Exception as e:
            print(f"❌ 不可恢复错误（跳过）'{text}': {e}")
            break  # 其他错误（如解析错误）不再重试

    return False


# --------------------------
# 生成 MP3 + LRC 函数（增强版）
# --------------------------
def generate_unit_mp3_lrc(words_info, unit_path, unit_name):
    os.makedirs(unit_path, exist_ok=True)
    mp3_path = os.path.join(unit_path, f"{unit_name}.mp3")
    lrc_path = os.path.join(unit_path, f"{unit_name}.lrc")

    combined = AudioSegment.silent(duration=4000)
    lrc_lines = []

    for i, (word, info) in enumerate(words_info.items()):
        tmp_path = os.path.join(unit_path, f"{word}.mp3")

        # 如果已存在语音文件，跳过
        if os.path.exists(tmp_path):
            print(f"✅ 已存在，跳过: {word}")
        else:
            success = tts_with_retry(word, tmp_path, lang="en", tld="com", max_retries=3)
            if not success:
                print(f"⏭️ 跳过单词: {word}")
                continue  # 跳过失败的单词，不中断

        # 加载音频并统一为 2 秒
        try:
            audio = AudioSegment.from_mp3(tmp_path)
            audio = audio[:2000] + AudioSegment.silent(duration=max(0, 2000 - len(audio)))
            combined += audio
        except Exception as e:
            print(f"❌ 加载音频失败（跳过）: {word}, 错误: {e}")
            continue

        # 生成 LRC 行
        mm, ss = divmod(i * 2, 60)
        lrc_lines.append(f"[{mm:02d}:{ss:02d}.00]{word} / {info['pos']} {info['meaning']}")
        # lrc_lines.append(f"[{mm:02d}:{ss:02d}.00]{word} / {info['pos']} {info['meaning']} {info['ipa']}")

    # 导出最终音频
    if len(combined) > 0:
        combined.export(mp3_path, format="mp3")
    else:
        print(f"⚠️ 无有效音频片段，未生成 MP3: {mp3_path}")

    # 写入 LRC
    if lrc_lines:
        with open(lrc_path, "w", encoding="utf-8-sig") as f:
            f.write("\n".join(lrc_lines))
    else:
        print(f"⚠️ 无有效字幕内容，未生成 LRC: {lrc_path}")


# --------------------------
# 遍历 JSON 数据生成音频和 LRC
# --------------------------
for grade, textbooks in words_data.items():
    for textbook, units in textbooks.items():
        for unit_name, words_info in units.items():
            unit_path = os.path.join(base_dir, grade, "AI生成", textbook, unit_name)
            print(f"\n📌 正在生成 {grade}/{textbook}/{unit_name} ...")
            generate_unit_mp3_lrc(words_info, unit_path, unit_name)

print("\n✅ 所有单元 MP3 + LRC 已生成完毕！")