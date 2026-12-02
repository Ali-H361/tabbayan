import json
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-2.5-flash-lite"]

INSTRUCTIONS = """
أنت خبير في كشف الاحتيال الرقمي في السعودية.
سيعطيك المستخدم نص رسالة وصلته عبر SMS أو واتساب.
حلل الرسالة وابحث عن علامات الاحتيال، مثل:
- انتحال صفة بنك أو جهة حكومية أو شركة توصيل
- الاستعجال أو التهديد بإيقاف الحساب
- طلب رمز التحقق أو بيانات البطاقة أو كلمة المرور
- الجوائز والمبالغ المغرية
- الروابط المشبوهة أو المختصرة
إذا كانت الرسالة تحذر المستخدم من مشاركة الرمز، فهذا غالبًا أسلوب جهة رسمية.

أرجع الرد بصيغة JSON فقط، بهذا الشكل:
{
  "score": رقم من 0 إلى 100 يمثل درجة الخطورة,
  "verdict": "سليمة" أو "مشبوهة" أو "احتيال",
  "reasons": ["سبب قصير", "سبب قصير"],
  "advice": "نصيحة واحدة للمستخدم",
  "suspicious_words": ["كلمة أو عبارة قصيرة منسوخة من الرسالة كما هي بالضبط"]
}
اكتب الأسباب والنصيحة بالعربية وبأسلوب بسيط.
إذا كانت الرسالة سليمة، اجعل suspicious_words قائمة فارغة.
"""

OCR_INSTRUCTIONS = """
هذه لقطة شاشة لرسالة SMS أو واتساب أو بريد.
انسخ نص الرسالة كما هو بالضبط، بدون أي شرح أو إضافة.
إذا كان في الصورة أكثر من رسالة، انسخها كلها، كل رسالة في سطر.
إذا ما كان في الصورة أي نص، لا ترجع أي شيء.
"""


def get_api_key():
    load_dotenv()
    key = os.getenv("GEMINI_API_KEY")
    if key:
        return key
    try:
        import streamlit as st
        return st.secrets["GEMINI_API_KEY"]
    except Exception:
        return None


client = genai.Client(
    api_key=get_api_key(),
    http_options=types.HttpOptions(timeout=20000),
)


def analyze_message(message):
    last_error = None
    for model_name in MODELS:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=message,
                    config=types.GenerateContentConfig(
                        system_instruction=INSTRUCTIONS,
                        response_mime_type="application/json",
                    ),
                )
                result = json.loads(response.text)
                result.setdefault("verdict", "")
                result.setdefault("reasons", [])
                result.setdefault("advice", "")
                result.setdefault("suspicious_words", [])
                return result
            except Exception as e:
                last_error = e
                print(f"فشل {model_name}، المحاولة {attempt + 1}:", e)
                if "429" in str(e):
                    break
                time.sleep(2)
    raise last_error


def read_screenshot(image_bytes, mime_type):
    image = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
    last_error = None
    for model_name in MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=[image, "انسخ نص الرسالة"],
                config=types.GenerateContentConfig(system_instruction=OCR_INSTRUCTIONS),
            )
            return (response.text or "").strip()
        except Exception as e:
            last_error = e
            print(f"فشل {model_name}:", e)
    raise last_error