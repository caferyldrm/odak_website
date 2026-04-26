import os
import random
import json
import asyncio
import traceback
from dotenv import load_dotenv

# Yeni google-genai SDK
from google import genai
from google.genai import types

from database import SessionLocal
from models.task import Task
from models.quiz import Quiz

# Çevresel değişkenleri yükle
load_dotenv()

# Gemini Ayarları
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

client = None
MODEL_NAME = "gemini-2.5-flash"

if GEMINI_API_KEY and GEMINI_API_KEY != "BURAYA_API_KEYINIZI_YAZIN":
    client = genai.Client(api_key=GEMINI_API_KEY)


def generate_smart_tasks(goal_title: str, task_count: int = 5, total_days: int = 0, description: str = "") -> list[str]:
    """
    Hedef başlığına (goal_title) göre kullanıcının yapması gereken spesifik ve anlamlı görevleri üretir.
    total_days > 0 ise hedef tarihine göre günlük plan oluşturur.
    Gemini API aktifse dinamik üretir. Aksi halde basit statik dönüşler sağlar.
    """
    # Hedef tarihine göre görev sayısını belirle
    if total_days > 0:
        # Her gün için 1 görev (max 90 görev, min 3)
        task_count = max(3, min(total_days, 90))
    
    if not client:
        # Fallback (AI API Key yoksa)
        fallback = []
        for i in range(task_count):
            day = i + 1
            fallback.append(f"Gün {day}: '{goal_title}' için çalışma yap")
        return fallback

    # Açıklama bilgisini prompt'a ekle
    desc_section = ""
    if description:
        desc_section = f"""
Kullanıcının bu hedef hakkında verdiği detaylı açıklama:
\"{description}\"
Bu açıklamadaki bilgileri dikkate alarak görevleri özelleştir. Kullanıcının seviyesini, beklentilerini ve özel isteklerini göz önünde bulundur.
"""

    # Hedef tarihine göre farklı prompt oluştur
    if total_days > 0:
        prompt = f"""
Sen dünya çapında ünlü bir eğitim koçu, müfredat tasarımcısı ve konu uzmanısın.
Kullanıcının hedefi: "{goal_title}"
{desc_section}
Kullanıcının bu hedefe ulaşmak için toplam {total_days} günü var.
Tam olarak {task_count} adet günlük görev üretmelisin.

ÖNEMLİ KURALLAR:
1. Her görev "Gün X:" ile başlamalı (X = 1'den {task_count}'a kadar sıralı).
2. Görevler "{goal_title}" konusunun gerçek içeriğine dayalı, teknik ve somut olmalı.
3. İlk günler temel/kolay konulardan başlamalı, son günlere doğru ileri seviye konulara geçmeli.
4. Her gün bir önceki günün bilgisi üzerine inşa etmeli (spiral müfredat yaklaşımı).
5. Görev başlıkları kısa, net ve EYLEM odaklı olmalı (maks 80 karakter).
6. Motivasyon cümleleri YAZMA - sadece o gün ne yapılacağını yaz.
7. Tekrar eden veya birbirine çok benzer görevler OLMASIN.

Örnek (30 günde Python öğren hedefi için ilk 5 gün):
["Gün 1: Python kur, terminal'de ilk 'Merhaba Dünya' programını çalıştır",
"Gün 2: Değişkenler (int, str, float, bool) öğren, 5 alıştırma çöz",
"Gün 3: input() ve print() ile kullanıcıdan veri alan program yaz",
"Gün 4: if/elif/else ile not hesaplama programı yaz",
"Gün 5: for ve while döngüleri ile çarpım tablosu oluştur"]

SADECE geçerli bir JSON string listesi döndür. Markdown, açıklama veya ek yorum KULLANMA.
Tam olarak {task_count} adet görev olmalı.
"""
    else:
        prompt = f"""
Sen dünya çapında ünlü bir kişisel gelişim ve eğitim koçusun.
Kullanıcının ulaşmak istediği hedef: "{goal_title}"
{desc_section}
Bu hedefe ulaşması için spesifik, somut ve uygulanabilir {task_count} adet görev belirle.
Her görev net bir eylem içermeli ve kolaydan zora doğru ilerlemeli.
Görevler "{goal_title}" konusunun gerçek içeriğine dayalı olmalı.
Görev başlıkları kısa olsun (maks 80 karakter).

SADECE geçerli bir JSON string listesi döndür. Markdown veya ek yorum KULLANMA.
"""
    
    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
            )
        )
        text = response.text.strip()
        
        # Markdown blocklarından (```json ... ```) temizle
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            if text.endswith("```"):
                text = text.rsplit("\n", 1)[0]
        
        tasks_list = json.loads(text)
        if isinstance(tasks_list, list) and len(tasks_list) > 0:
            return tasks_list[:task_count]
        else:
            raise ValueError("Geçersiz JSON listesi")
            
    except Exception as e:
        print(f"Gemini AI Task Generation Error: {e}")
        # Hata durumunda akıllı fallback
        fallback = []
        base_tasks = [
            f"{goal_title} - Temel Araştırma",
            f"{goal_title} - Kavramları Öğren",
            f"{goal_title} - İlk Uygulamaya Başla",
            f"{goal_title} - Pratik Yap",
            f"{goal_title} - Değerlendirme ve İlerleme"
        ]
        for i in range(task_count):
            if i < len(base_tasks):
                fallback.append(base_tasks[i])
            else:
                fallback.append(f"Gün {i+1}: {goal_title} çalışması")
        return fallback

def generate_daily_smart_advice(goal_title: str, next_task_title: str, day_number: int) -> str:
    """
    Bugün yapılması gereken görev(ler)e dayanarak motive edici, hedefe özel çok kısa bir cümle üretir.
    """
    if not client:
        # Fallback
        advices = [
            f"Günün tavsiyesi: '{next_task_title}' görevine bugün odaklan.",
            f"Gün {day_number}! Bugünkü hedefin '{next_task_title}'.",
            f"Başarının sırrı devamlılıktır. '{next_task_title}' ile devam et."
        ]
        return random.choice(advices)

    prompt = f"""
Sen son derece bilge, enerjik ve empatik bir 'AI Koç'sun.
Kullanıcının büyük hedefi: "{goal_title}"
Kullanıcının serüvendeki günü: {day_number}. gün
Bugün odaklanacağı görev: "{next_task_title}"

Kullanıcı seni her gün uygulamayı açtığında görecek.
Lütfen ona en fazla 2 cümlelik, ilham verici, harika bir günün koçluk masajı ver. 
Sıradan tavsiyeler vermek yerine, bu görevin ("{next_task_title}") onu "{goal_title}" hedefine nasıl devasa bir adım yaklaştırdığını vurgulayarak içindeki ateşi yak! 
Başında "Merhaba" filan OLMASIN, doğrudan o çarpıcı, enerjik cümlenle başla. Sen dili kullan.
"""
    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt
        )
        text = response.text.strip()
        return text
    except Exception as e:
        print(f"Gemini AI Advice Generation Error: {e}")
        return f"Hedefin: {goal_title}. Bugünkü kritik adımın: {next_task_title}. Harika bir gün seni bekliyor!"


def generate_task_quiz(goal_title: str, task_title: str, question_count: int = 5) -> list[dict]:
    """
    Belirli bir hedefin, sadece bir alt görevinde kullanıcının o konuyu öğrenip öğrenmediğini
    test eden şıklı quiz soruları üretir.
    """
    if not client:
        # Fallback Quiz Data
        return _get_fallback_quiz(task_title)

    prompt = f"""
Sen zeki bir eğitmensin.
Kullanıcının Hedefi: "{goal_title}"
Kullanıcının Bitirdiği Görev: "{task_title}"

Kullanıcının bu konuyu gerçekten kavrayıp kavramadığını test etmek için ezbere dayalı SIKICI sorular YERİNE, gerçek hayat senaryoları (Örneğin: "Bir projede şu sorun çıktığında nasıl çözersin?") ve pratik durumlara dayalı, düşündürücü 5 soruluk bir sınav hazırla. Lütfen DİREKT olarak raw JSON array formatında yanıt ver, kesinlikle Markdown veya ekstra text kullanma.
[
    {{
        "question": "Senaryo veya soru metni",
        "options": ["A", "B", "C", "D"],
        "correct_index": 0,
        "explanation": "Doğru cevabın mantıklı bir açıklaması"
    }}
]
"""
    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
            )
        )
        text = response.text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            if text.endswith("```"):
                text = text.rsplit("\n", 1)[0]
        quiz_data = json.loads(text)
        return quiz_data[:question_count]
    except Exception as e:
        print(f"Gemini Quiz Generation Error, falling back to offline quiz: {e}")
        # Hata durumunda (Kota vs) kullanıcıyı engellememek için OFFLINE / YEDEK sınav döndürüyoruz
        return _get_fallback_quiz(task_title)

def generate_final_goal_quiz(goal_title: str, question_count: int = 5) -> list[dict]:
    """
    Tüm hedef tamamlandığında genel değerlendirme sınavı üretir.
    """
    if not client:
        return [
            {
                "question": f"'{goal_title}' macerasını nasıl bitirdin?",
                "options": ["Başarıyla", "Eh", "Kötü", "Haberim yok"],
                "correct_index": 0
            }
        ] * question_count

    prompt = f"""
Kullanıcı devasa bir hedefin sonuna geldi: "{goal_title}".
Bu epik maceranın sonunda onun edindiği yetkinlikleri, bakış açısını veya bilgileri ölçen 5 soruluk bir "FİNAL BOSS SINAVI" hazırla. Sorular oldukça zorlayıcı, ezberden uzak ve tamamen gerçek bir profesyonelin veya uzmanın karşılaşabileceği vakalar (case studies) üzerinden kurgulansın.
Lütfen SADECE geçerli bir JSON listesi dön, Markdown ya da fazladan metin kullanma.
Format:
[
    {{
        "question": "Vaka/Senaryo tabanlı epik final sorusu?",
        "options": ["Pratik Çözüm A", "B", "C", "D"],
        "correct_index": 1,
        "explanation": "Bu seçeneğin bu senaryoda neden hayati önem taşıdığının çarpıcı açıklaması"
    }}
]
"""
    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
            )
        )
        text = response.text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            if text.endswith("```"):
                text = text.rsplit("\n", 1)[0]
        quiz_data = json.loads(text)
        return quiz_data[:question_count]
    except Exception as e:
        print(f"Gemini Final Quiz Generation Error, falling back: {e}")
        return [
            {
                "question": f"'{goal_title}' ana hedefine olan yolculuğunuzun en temel kazanımı nedir?",
                "options": ["Gelişim, çaba, deneyim", "Sadece bitirmiş olmak", "Kararsızım", "Unutulup gidecek bir hedefti"],
                "correct_index": 0,
                "explanation": "Asıl başarı sonuç değil, Oraya gidilen yoldaki serüven boyunca kazanılan vizyondur!"
            }
        ]

async def generate_quiz_on_demand(goal_title: str, task_title: str, question_count: int = 5) -> list[dict]:
    """
    On-demand (anında) quiz üretir. Görev tamamlanırken çağrılır.
    Maksimum 3 deneme, exponential backoff ve model fallback ile çalışır.
    BU FONKSİYON HİÇBİR ZAMAN EXCEPTION FIRLATMAZ - her zaman geçerli quiz verisi döndürür.
    """
    if not client:
        # AI yoksa fallback quiz döndür
        return _get_fallback_quiz(task_title)

    prompt = f"""
Sen "{goal_title}" alaninda uzman bir egitmensin.
Kullanicinin bugun tamamladigi gorev: "{task_title}"

Bu gorevle DOGRUDAN ILGILI, o konunun teknik/pratik bilgisini olcen {question_count} adet soru hazirla.

COK ONEMLI KURALLAR:
- Sorular KESINLIKLE "{task_title}" konusunun icerigi hakkinda olsun.
- Ornegin gorev "Python degiskenler ve veri tipleri" ise, sorular Python degisken tipleri, atama, tip donusumu gibi GERCEK TEKNIK konularda olsun.
- Ornegin gorev "Ingilizce past tense ogren" ise, sorular gercek past tense gramer sorulari olsun.
- Motivasyon, kisisel gelisim veya genel tavsiye sorulari SORMA. Sadece konunun kendisini sor.
- Her soru bir senaryo veya pratik durum icersin.
- 4 sik olsun, sadece 1 tanesi dogru.

DIREKT olarak raw JSON array formatinda yanit ver:
[
    {{
        "question": "Konuyla ilgili teknik/pratik soru",
        "options": ["A", "B", "C", "D"],
        "correct_index": 0,
        "explanation": "Dogru cevabin teknik aciklamasi"
    }}
]
"""
    # Denenecek modeller: birincil model başarısız olursa yedek modeli dene
    FALLBACK_MODEL = "gemini-2.0-flash"
    models_to_try = [MODEL_NAME, FALLBACK_MODEL]
    
    max_attempts = 3
    for attempt in range(max_attempts):
        try:
            # Her denemede hangi modeli kullanacağımızı belirle
            current_model = models_to_try[0] if attempt < 2 else models_to_try[1]
            
            # Timeout: ilk denemede 30s, sonrakilerde 45s
            timeout_seconds = 30.0 if attempt == 0 else 45.0
            
            response = await asyncio.wait_for(
                asyncio.to_thread(
                    client.models.generate_content,
                    model=current_model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                    )
                ),
                timeout=timeout_seconds
            )
            text = response.text.strip()
            if text.startswith("```"):
                text = text.split("\n", 1)[1]
                if text.endswith("```"):
                    text = text.rsplit("\n", 1)[0]

            quiz_data = json.loads(text)
            if isinstance(quiz_data, list) and len(quiz_data) > 0:
                print(f"[OK] Quiz generated successfully with {current_model} (Attempt {attempt+1})")
                return quiz_data[:question_count]
            else:
                raise ValueError("Gecersiz JSON listesi")

        except asyncio.TimeoutError:
            print(f"Quiz generation timeout (Attempt {attempt+1}, model={current_model}) for: {task_title}")
            if attempt < max_attempts - 1:
                # Exponential backoff: 2s, 4s
                await asyncio.sleep(2 ** (attempt + 1))
        except Exception as e:
            print(f"Quiz generation error (Attempt {attempt+1}, model={current_model}): {e}")
            if attempt < max_attempts - 1:
                # Exponential backoff: 2s, 4s
                await asyncio.sleep(2 ** (attempt + 1))

    # Tüm denemeler başarısız → fallback quiz
    print(f"[FALLBACK] All {max_attempts} quiz generation attempts failed for: {task_title}")
    return _get_fallback_quiz(task_title)


async def generate_chat_response(message: str, user_context: dict, chat_history: list = None) -> str:
    """
    Kullanıcının AI Koç ile sohbet mesajına kişiselleştirilmiş cevap üretir.
    user_context: hedefler, görevler, XP, seviye, seri bilgisi gibi tüm veriler.
    chat_history: Son mesajlar listesi [{"role": "user"/"assistant", "content": "..."}]
    """
    if not client:
        return _get_fallback_chat_response(message)

    # Kullanıcı bağlamını yapısal metin haline dönüştür
    goals_text = ""
    if user_context.get("goals"):
        for g in user_context["goals"]:
            goals_text += f"\n  - Hedef: \"{g['title']}\" (İlerleme: %{g['progress']}, " \
                          f"Toplam Görev: {g['total_tasks']}, Tamamlanan: {g['completed_tasks']}, " \
                          f"Kategori: {g.get('category', 'belirtilmemiş')})"
            if g.get("next_task"):
                goals_text += f"\n    → Sıradaki görev: \"{g['next_task']}\""

    # Sohbet geçmişini prompt'a ekle
    history_text = ""
    if chat_history:
        history_text = "\n\nSON SOHBET GEÇMİŞİ (en eskiden en yeniye):"
        for msg in chat_history[-10:]:  # Son 10 mesaj
            role_label = "Kullanıcı" if msg["role"] == "user" else "Sen (AI Koç)"
            history_text += f"\n  {role_label}: {msg['content']}"
        history_text += "\n\n(Yukarıdaki geçmişi dikkate alarak tutarlı ve bağlamsal cevap ver. Aynı şeyleri tekrarlama.)"

    # Mood bilgisi
    mood_text = ""
    if user_context.get("mood"):
        m = user_context["mood"]
        mood_labels = {1: "çok kötü", 2: "kötü", 3: "normal", 4: "iyi", 5: "harika"}
        energy_labels = {1: "tükenmiş", 2: "düşük", 3: "orta", 4: "yüksek", 5: "çok enerjik"}
        mood_text = f"\n\nBUGÜNKÜ RUH HALİ: {mood_labels.get(m.get('mood', 3), 'normal')}, Enerji: {energy_labels.get(m.get('energy', 3), 'orta')}"
        if m.get("note"):
            mood_text += f" (Not: {m['note']})"
        mood_text += "\n(Kullanıcının ruh haline göre tonunu ayarla: düşük mood/enerji = daha nazik ve anlayışlı, yüksek = daha enerjik ve iddialı)"

    prompt = f"""Sen "Odak AI Koç"sun - son derece bilge, empatik, enerjik ve gerçek bir mentor gibi davranan kişisel üretkenlik koçu.

KULLANICI PROFİLİ:
- Kullanıcı adı: {user_context.get('username', 'Kullanıcı')}
- Seviye: {user_context.get('level', 1)}
- XP: {user_context.get('xp', 0)}
- Günlük seri: {user_context.get('streak', 0)} gün
- Toplam tamamlanan görev: {user_context.get('total_completed_tasks', 0)}

AKTİF HEDEFLERİ:{goals_text if goals_text else ' Henüz aktif hedef yok.'}{mood_text}{history_text}

KULLANICININ MESAJI: "{message}"

KURALLAR:
1. Cevabın kısa ve öz olsun (maksimum 3-4 cümle), ama son derece KİŞİSELLEŞTİRİLMİŞ.
2. Kullanıcının gerçek verilerinden (hedefler, ilerleme, görevler) referans ver.
3. Eğer kullanıcı bir konuda yardım istiyorsa, somut ve uygulanabilir tavsiye ver.
4. Eğer motivasyon istiyorsa, verilerine dayanarak motive et (ör: "3 günlük serin harika!").
5. Eğer ne yapacağını soruyorsa, sıradaki görevini belirt ve nasıl yaklaşacağına dair ipucu ver.
6. Sıcak, samimi ama profesyonel bir ton kullan. Sen dili kullan.
7. Emoji kullan, ama abartma (mesaj başına 1-2).
8. Asla kullanıcıya "bir koç olarak..." veya "bir AI olarak..." gibi giriş yapma, doğrudan cevap ver.
9. Önceki sohbet geçmişi varsa, bağlamı koru ve tutarlı ol.
"""

    try:
        response = await asyncio.wait_for(
            asyncio.to_thread(
                client.models.generate_content,
                model=MODEL_NAME,
                contents=prompt
            ),
            timeout=30.0
        )
        text = response.text.strip()
        return text
    except Exception as e:
        print(f"AI Chat Error: {e}")
        return _get_fallback_chat_response(message)


async def generate_weekly_report(user_context: dict) -> dict:
    """
    Kullanıcının haftalık performans raporunu AI ile üretir.
    """
    if not client:
        return _get_fallback_weekly_report(user_context)

    goals_text = ""
    if user_context.get("goals"):
        for g in user_context["goals"]:
            goals_text += f"\n  - \"{g['title']}\": %{g['progress']} ilerleme, " \
                          f"{g['completed_tasks']}/{g['total_tasks']} görev tamamlandı"

    prompt = f"""Sen bir üretkenlik analisti ve koçsun.
Kullanıcının durumunu analiz et ve kısa bir haftalık rapor oluştur.

KULLANICI VERİLERİ:
- Seviye: {user_context.get('level', 1)}, XP: {user_context.get('xp', 0)}
- Günlük seri: {user_context.get('streak', 0)} gün
- Toplam tamamlanan görev: {user_context.get('total_completed_tasks', 0)}

AKTİF HEDEFLER:{goals_text if goals_text else ' Hedef yok.'}

Aşağıdaki JSON formatında bir haftalık rapor döndür:
{{
    "summary": "2-3 cümlelik genel değerlendirme (samimi, motive edici ton)",
    "strengths": ["Güçlü yön 1", "Güçlü yön 2"],
    "improvements": ["Geliştirilecek alan 1", "Geliştirilecek alan 2"],
    "tip_of_the_week": "Haftanın somut, uygulanabilir üretkenlik tavsiyesi",
    "score": 75
}}

score: 0-100 arası genel performans skoru (veriye dayalı).
SADECE geçerli JSON döndür, ek metin kullanma.
"""

    try:
        response = await asyncio.wait_for(
            asyncio.to_thread(
                client.models.generate_content,
                model=MODEL_NAME,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                )
            ),
            timeout=30.0
        )
        text = response.text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            if text.endswith("```"):
                text = text.rsplit("\n", 1)[0]
        report = json.loads(text)
        return report
    except Exception as e:
        print(f"AI Weekly Report Error: {e}")
        return _get_fallback_weekly_report(user_context)


async def generate_smart_insights(user_context: dict) -> list[dict]:
    """
    Kullanıcı verisine dayalı 3 akıllı içgörü üretir.
    """
    if not client:
        return _get_fallback_insights(user_context)

    goals_text = ""
    if user_context.get("goals"):
        for g in user_context["goals"]:
            goals_text += f"\n  - \"{g['title']}\": %{g['progress']} tamamlandı, " \
                          f"{g['completed_tasks']}/{g['total_tasks']} görev"
            if g.get("days_remaining") is not None:
                goals_text += f", {g['days_remaining']} gün kaldı"

    prompt = f"""Kullanıcının verilerini analiz ederek TAM OLARAK 3 adet kişiselleştirilmiş içgörü üret.

VERİLER:
- Seviye: {user_context.get('level', 1)}, XP: {user_context.get('xp', 0)}
- Seri: {user_context.get('streak', 0)} gün
- Toplam tamamlanan: {user_context.get('total_completed_tasks', 0)}
- Hedefler:{goals_text if goals_text else ' Yok'}

Her içgörü şu formatlarda olabilir:
- "trend": Bir eğilim tespiti (ör: "En hızlı ilerlediğin hedef X")
- "warning": Dikkat gerektiren durum (ör: "Y hedefinde yavaşlama var")  
- "motivation": Motive edici veri tespiti (ör: "Bu hızla Z hedefe X gün erken ulaşırsın")

JSON formatında döndür:
[
    {{
        "type": "trend|warning|motivation",
        "icon": "uygun bir emoji",
        "title": "Kısa başlık (max 6 kelime)",
        "description": "1-2 cümle açıklama, VERİYE DAYALI olsun"
    }}
]

SADECE JSON döndür, 3 adet olsun.
"""

    try:
        response = await asyncio.wait_for(
            asyncio.to_thread(
                client.models.generate_content,
                model=MODEL_NAME,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                )
            ),
            timeout=30.0
        )
        text = response.text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            if text.endswith("```"):
                text = text.rsplit("\n", 1)[0]
        insights = json.loads(text)
        if isinstance(insights, list):
            return insights[:3]
        return _get_fallback_insights(user_context)
    except Exception as e:
        print(f"AI Insights Error: {e}")
        return _get_fallback_insights(user_context)


# ──────────── FALLBACK FONKSİYONLARI ────────────

def _get_fallback_chat_response(message: str) -> str:
    """AI devre dışıyken sohbet fallback'i."""
    responses = [
        "Harika bir soru! 🎯 Hedeflerine odaklanmaya devam et. Sıradaki görevini tamamlayarak momentum kazan.",
        "Bugün küçük bir adım bile büyük fark yaratır! 💪 Dashboard'dan sıradaki görevine göz at.",
        "Seninle gurur duyuyorum! 🌟 Her gün biraz daha ilerliyorsun. Devam et!",
    ]
    return random.choice(responses)


def _get_fallback_weekly_report(user_context: dict) -> dict:
    """AI devre dışıyken haftalık rapor fallback'i."""
    total = user_context.get("total_completed_tasks", 0)
    streak = user_context.get("streak", 0)
    score = min(100, (total * 5) + (streak * 10))
    return {
        "summary": f"Bu haftaki performansın değerlendiriliyor. {total} görev tamamladın ve {streak} günlük serin var.",
        "strengths": ["Hedeflerini takip ediyorsun", "Düzenli olarak giriş yapıyorsun"],
        "improvements": ["Günlük serini artırmayı dene", "Daha fazla görev tamamlayarak XP kazan"],
        "tip_of_the_week": "Pomodoro tekniğini dene: 25 dakika odaklan, 5 dakika mola. Verimlilik katlanır!",
        "score": score
    }


def _get_fallback_insights(user_context: dict) -> list[dict]:
    """AI devre dışıyken içgörü fallback'i."""
    insights = []
    streak = user_context.get("streak", 0)
    total = user_context.get("total_completed_tasks", 0)

    if streak > 0:
        insights.append({
            "type": "motivation",
            "icon": "🔥",
            "title": f"{streak} Günlük Seri!",
            "description": f"Harika gidiyorsun! {streak} gündür aralıksız devam ediyorsun. Bu disiplini koru."
        })
    else:
        insights.append({
            "type": "warning",
            "icon": "⚡",
            "title": "Seriyi Başlat",
            "description": "Bugün bir görev tamamlayarak yeni bir seri başlatabilirsin!"
        })

    if total > 5:
        insights.append({
            "type": "trend",
            "icon": "📈",
            "title": "İstikrarlı İlerleme",
            "description": f"Toplam {total} görev tamamladın. Bu seni hedeflerine yaklaştırıyor."
        })
    else:
        insights.append({
            "type": "trend",
            "icon": "🚀",
            "title": "Yolculuk Başlıyor",
            "description": "İlk görevlerini tamamlamaya başla, momentum kazanmak her şeyi kolaylaştırır."
        })

    insights.append({
        "type": "motivation",
        "icon": "💎",
        "title": "Seviye Atlama Yakın",
        "description": f"Seviye {user_context.get('level', 1)}'desin. Birkaç görev daha tamamla ve seviye atla!"
    })

    return insights


def _get_fallback_quiz(task_title: str) -> list[dict]:
    """AI başarısız olduğunda veya devre dışı olduğunda döndürülen yedek quiz."""
    return [
        {
            "question": f"'{task_title}' konusunu tamamlarken en onemli kazanimınız neydi?",
            "options": ["Konuyu derinlemesine kavradim", "Temel bilgileri ogrendim", "Biraz daha calismaliyim", "Henuz tam anlamadim"],
            "correct_index": 0,
            "explanation": "Bir gorevi tamamlarken derinlemesine kavramak en iyi sonucu verir."
        },
        {
            "question": "Ogrendiginiz bilgileri pratikte nasil kullanirsiniz?",
            "options": ["Hemen bir proje uzerinde uygularim", "Not alir sonra bakarim", "Sadece okurum", "Emin degilim"],
            "correct_index": 0,
            "explanation": "Bilgiyi hemen uygulamak ogrenmeyi kalici hale getirir."
        },
        {
            "question": "Bu gorevde en cok zorlanan kisim hangisiydi?",
            "options": ["Kavramlari anlamak", "Pratik uygulama", "Zaman yonetimi", "Zorlanmadim"],
            "correct_index": 0,
            "explanation": "Zorluklari tanimak gelisimin ilk adimidir."
        },
        {
            "question": "Hedefine ulasmak icin bir sonraki adimin ne olmali?",
            "options": ["Ogrendiklerimi pekistirmek", "Yeni konulara gecmek", "Mola vermek", "Kararsizim"],
            "correct_index": 0,
            "explanation": "Pekistirme, uzun vadeli basarinin anahtaridir."
        },
        {
            "question": "Bu gorevi tamamladiktan sonra kendinize guveniniz artti mi?",
            "options": ["Evet, belirgin sekilde", "Biraz artti", "Degismedi", "Azaldi"],
            "correct_index": 0,
            "explanation": "Her tamamlanan gorev ozguveninizi artirmali ve sizi hedefe yaklastirmalidir."
        }
    ]
