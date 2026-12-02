import html
from urllib.parse import quote

import streamlit as st

from analyzer import analyze_message, read_screenshot
from links import find_urls, check_url
from qr import read_qr


def level(score):
    if score >= 60:
        return "bad", "خطر عالي"
    elif score >= 30:
        return "warn", "مشبوهة"
    else:
        return "ok", "غالبًا سليمة"


def highlight(text, words):
    safe = html.escape(text)
    for word in words:
        word = str(word).strip()
        if len(word) < 2:
            continue
        safe_word = html.escape(word)
        safe = safe.replace(safe_word, f"<mark>{safe_word}</mark>")
    return safe.replace("\n", "<br>")


def build_report(score, result, link_results, message):
    css_class, label = level(score)

    report = f'<div class="card {css_class}">'
    report += f'<div class="score"><div class="num">{score}<small>/100</small></div>'
    report += f'<div><div class="lvl">{label}</div><div class="src">حكم الذكاء الاصطناعي: {html.escape(str(result["verdict"]))}</div></div></div>'
    report += f'<div class="meter"><i style="width:{score}%"></i></div>'
    report += '<div class="scale"><span>سليمة</span><span>مشبوهة</span><span>خطر</span></div>'

    report += '<div class="sec">الرسالة</div>'
    report += f'<div class="msg">{highlight(message, result["suspicious_words"])}</div>'

    report += '<div class="sec">ليش هذي الدرجة؟</div><ul class="why">'
    for reason in result["reasons"]:
        report += f'<li><span class="src">الذكاء الاصطناعي</span>{html.escape(str(reason))}</li>'

    for r in link_results:
        r_class, _ = level(r["score"])
        report += f'<li class="{r_class}"><span class="src">الرابط: {html.escape(r["host"])} (درجته {r["score"]})</span>'
        if r["warnings"]:
            report += "<br>".join(html.escape(w) for w in r["warnings"])
        else:
            report += "ما فيه علامات واضحة في شكل الرابط"
        report += "</li>"
    report += "</ul>"

    report += f'<div class="sec">وش تسوي؟</div><p>{html.escape(str(result["advice"]))}</p>'
    report += "</div>"
    return report


def share_text(score, label, result):
    lines = [f"تنبيه: وصلتني رسالة وفحصتها بـ تبيَّن، والنتيجة: {label} ({score}/100)."]
    for reason in result["reasons"][:3]:
        lines.append("- " + str(reason))
    lines.append("انتبهوا لو وصلتكم رسالة مثلها، ولا تضغطون على روابطها.")
    return "\n".join(lines)


SAMPLES = {
    "تقليد أبشر": "تنبيه من أبشر: سيتم إيقاف خدماتك خلال 24 ساعة لعدم تحديث البيانات. حدث بياناتك الآن: https://absher-sa.online/login",
    "رسوم شحنة": "شحنتك من سبل معلقة بسبب عدم سداد رسوم التوصيل 9 ريال، ادفع الآن: bit.ly/spl-pay",
    "طلب كود": "هلا، معك موظف خدمة العملاء في البنك. وصلتك رسالة فيها كود؟ أرسله لي عشان نكمل تحديث حسابك",
    "رمز حقيقي": "رمز التحقق لعملية الدفع هو 4821. لا تشاركه مع أي شخص، البنك لن يطلبه منك أبدًا.",
}

STEPS = [
    ("الصق الرسالة", "انسخ رسالة SMS أو واتساب اللي شاكّ فيها، أو ارفع لقطة شاشة، أو صوّر كود QR."),
    ("اضغط حلّل", "تبيَّن يفحص الروابط اللي في الرسالة، والذكاء الاصطناعي يقرأ أسلوبها."),
    ("اقرأ التقرير", "تطلع لك درجة خطورة من 100، والأسباب، ووش تسوي، وتقدر تحذّر أهلك بضغطة."),
]

FEATURES = [
    ("يفهم العربي والعامية", "الذكاء الاصطناعي يقرأ الرسالة ويفهم أسلوب الاحتيال، سواء كانت فصحى أو عامية."),
    ("يكشف الروابط المزيفة", "يفك الروابط المختصرة ويوريك وين توديك، ويكشف المواقع اللي تقلّد الجهات الرسمية."),
    ("يقرأ الصور", "ترفع لقطة شاشة للرسالة أو تصوّر كود QR، ويقرأ اللي فيها ويحلله."),
    ("يشرح سبب الحكم", "يظلل الكلمات المشبوهة داخل الرسالة، ويقول لك ليش شكّ فيها."),
    ("يحمي غيرك", "تنسخ تحذير جاهز وترسله لأهلك في واتساب بضغطة وحدة."),
    ("عرض آمن", "أي نص من الرسالة يتنظف قبل ما ينعرض، فما يقدر أحد يحقن كود داخل الصفحة."),
]


def use_sample(text):
    st.session_state["msg"] = text
    st.session_state["run"] = True


@st.cache_data(show_spinner=False)
def cached_analyze(text):
    return analyze_message(text)


st.set_page_config(page_title="تبيَّن", layout="wide")

with open("style.css", encoding="utf-8") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

if st.query_params.get("demo") == "scam":
    st.markdown(
        '<div class="demo">'
        '<div class="demo-icon">!</div>'
        '<div class="demo-title">توقّف، هذا الرابط كان ممكن يكون فخ</div>'
        '<p>فتحت كود QR بدون ما تتأكد منه. لو كان هذا الكود من محتال، كان ممكن الحين تكون في صفحة تطلب منك رقم بطاقتك أو رمز التحقق.</p>'
        '<p>هذي صفحة تجريبية من مشروع تبيَّن، وما صار لك شي.</p>'
        '<div class="demo-tips"><b>قبل ما تفتح أي كود QR:</b>'
        '<span>تأكد إن الملصق مو ملزّق فوق ملصق ثاني</span>'
        '<span>شوف الرابط قبل ما تفتحه</span>'
        '<span>افحصه بـ تبيَّن</span></div>'
        '<a class="demo-btn" href="/" target="_self">افحص الروابط بـ تبيَّن</a>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.stop()

st.markdown(
    '<div class="hero">'
    '<div class="title">تبيَّن</div>'
    '<p class="lead">قبل ما تضغط على أي رابط أو ترسل أي رمز، تأكد. الصق الرسالة اللي وصلتك، أو ارفع لقطة شاشة، أو صوّر كود QR، ويقول لك تبيَّن إذا كانت احتيال، وليش.</p>'
    '<div class="pills"><span>يفهم العربي والعامية</span><span>يفك الروابط المختصرة</span><span>يقرأ الصور وأكواد QR</span><span>يشرح سبب الحكم</span></div>'
    '</div>',
    unsafe_allow_html=True,
)

col_input, col_result = st.columns([1, 1.1], gap="large")

with col_input:
    tab_text, tab_shot, tab_qr = st.tabs(["نص الرسالة", "لقطة شاشة", "صورة QR"])

    with tab_text:
        message = st.text_area("الصق رسالة SMS أو واتساب، أو رابط لوحده", height=180, key="msg")
        clicked = st.button("حلّل الرسالة", type="primary") or st.session_state.pop("run", False)

        st.caption("أو جرّب مثال جاهز:")
        with st.container(key="samples"):
            sample_cols = st.columns(len(SAMPLES))
            for col, (name, text) in zip(sample_cols, SAMPLES.items()):
                col.button(name, on_click=use_sample, args=(text,))

    with tab_shot:
        shot = st.file_uploader("ارفع لقطة شاشة للرسالة", type=["png", "jpg", "jpeg", "webp"], key="shot_file")
        if shot is not None:
            st.image(shot, width=260)
        shot_clicked = st.button("اقرأ الصورة وحلّلها", type="primary", key="shot_button")
        st.caption("الصورة تنرسل للذكاء الاصطناعي عشان يقرأ النص اللي فيها.")

        with tab_qr:
            use_camera = st.toggle("صوّر بالكاميرا بدل رفع صورة", key="use_camera")
        if use_camera:
            st.caption("وجّه الكاميرا على الكود، واضغط Take Photo، وبعدها افحص الكود.")
            with st.container(key="camera"):
                qr_image = st.camera_input("الكاميرا", label_visibility="collapsed")
        else:
            qr_image = st.file_uploader("ارفع صورة فيها كود QR", type=["png", "jpg", "jpeg"], key="qr_file")
            if qr_image is not None:
                st.image(qr_image, width=220)
        qr_clicked = st.button("افحص الكود", type="primary", key="qr_button")

    if shot_clicked:
        if shot is None:
            st.warning("ارفع صورة أول")
        else:
            shot_text = None
            with st.spinner("جاري قراءة الصورة..."):
                try:
                    shot_text = read_screenshot(shot.getvalue(), shot.type)
                except Exception as e:
                    print("الخطأ:", e)
            if not shot_text:
                st.error("ما قدرت أقرأ نص من الصورة. جرّب صورة أوضح.")
            else:
                st.caption("النص اللي قريناه من الصورة:")
                st.code(shot_text, language=None)
                message = shot_text
                clicked = True

    if qr_clicked:
        if qr_image is None:
            st.warning("ارفع صورة أو صوّر الكود أول")
        else:
            qr_text = read_qr(qr_image.getvalue())
            if qr_text is None:
                st.error("ما قدرت ألقى كود QR في الصورة. جرّب صورة أوضح أو أقرب للكود.")
            else:
                st.caption("محتوى الكود:")
                st.code(qr_text, language=None)
                message = qr_text
                clicked = True

with col_result:
    if not clicked:
        st.markdown('<div class="card"><div class="empty"><b>التقرير يطلع هنا</b>الصق رسالة، أو ارفع لقطة شاشة، أو صوّر كود QR.</div></div>', unsafe_allow_html=True)
    elif message.strip() == "":
        st.warning("اكتب الرسالة أول")
    else:
        link_results = []
        for url in find_urls(message):
            link_results.append(check_url(url))

        link_notes = ""
        for r in link_results:
            link_notes += f"\nالرابط {r['host']}: " + "، ".join(r["warnings"])

        result = None
        with st.spinner("جاري التحليل..."):
            try:
                result = cached_analyze(message + "\n\nنتائج فحص الروابط:" + link_notes)
            except Exception as e:
                print("الخطأ:", e)
                st.error("حدث خطأ أثناء تحليل الرسالة، الرجاء المحاولة لاحقًا.")

        if result is not None:
            score = int(result.get("score", 0))
            for r in link_results:
                if r["score"] > score:
                    score = r["score"]

            st.markdown(build_report(score, result, link_results, message), unsafe_allow_html=True)

            css_class, label = level(score)
            if css_class != "ok":
                st.markdown('<div class="sec">حذّر أهلك وأصدقاءك</div>', unsafe_allow_html=True)
                warning_text = share_text(score, label, result)
                st.code(warning_text, language=None)
                st.link_button("أرسل التحذير بواتساب", "https://wa.me/?text=" + quote(warning_text))


steps_html = '<div class="section-title">كيف تستخدمه</div><div class="grid">'
number = 1
for title, text in STEPS:
    steps_html += f'<div class="box"><div class="step">{number}</div><b>{title}</b><p>{text}</p></div>'
    number += 1
steps_html += "</div>"
st.markdown(steps_html, unsafe_allow_html=True)

features_html = '<div class="section-title">وش يميز تبيَّن</div><div class="grid">'
for title, text in FEATURES:
    features_html += f'<div class="box feature"><b>{title}</b><p>{text}</p></div>'
features_html += "</div>"
st.markdown(features_html, unsafe_allow_html=True)

st.markdown(
    '<div class="footer">إذا شكّيت في رسالة، تواصل مع الجهة من تطبيقها أو رقمها الرسمي.'
    '<div class="author" dir="ltr">Developed by <span>Ali Haider Aljobarah</span></div>'
    '</div>',
    unsafe_allow_html=True,
)