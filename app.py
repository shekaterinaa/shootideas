import os
import uuid
import requests
import re
import base64
from flask import Flask, request, jsonify, render_template

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 200 * 1024 * 1024

GIGACHAT_AUTH_KEY = os.environ.get("GIGACHAT_AUTH_KEY", "ВАШ_КЛЮЧ_АВТОРИЗАЦИИ_ЗДЕСЬ")

def get_access_token():
    url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json",
        "RqUID": str(uuid.uuid4()),
        "Authorization": f"Basic {GIGACHAT_AUTH_KEY}"
    }
    payload = {"scope": "GIGACHAT_API_PERS"}
    response = requests.post(url, headers=headers, data=payload, verify=False, timeout=30)
    response.raise_for_status()
    return response.json()["access_token"]

def download_image(file_id, token):
    url = f"https://api.giga.chat/v1/files/{file_id}/content"
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/jpeg"}
    response = requests.get(url, headers=headers, verify=False, timeout=60)
    response.raise_for_status()
    return base64.b64encode(response.content).decode('utf-8')

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/generate_ideas", methods=["POST"])
def generate_ideas():
    try:
        location = request.form.get("location", "")
        time_of_day = request.form.get("time", "")
        weather = request.form.get("weather", "")
        shoot_type = request.form.get("shoot_type", "portrait")
        model_desc = request.form.get("model", "")
        props = request.form.get("props", "")

        token = get_access_token()

        prompt = f"""Ты — профессиональный фотограф и арт-директор.
Локация: {location}
Время суток: {time_of_day}
Погода: {weather}
Тип съёмки: {shoot_type}
Описание модели: {model_desc}
Реквизит: {props}

Предложи 3 РАЗНЫХ варианта концепции для этой съёмки. Для каждого варианта напиши ПОДРОБНО:
- Название концепции
- Ракурс и композицию
- Цветовую схему и свет
- Настроение и эмоцию
- Детали (реквизит, поза, взаимодействие с локацией)

Также составь ОДИН общий подробный чек-лист для фотографа.
Разбей его строго на 4 блока:
📸 РЕКВИЗИТ И ПОДГОТОВКА
(список с тире, что взять на съемку и как подготовить модель)

💡 СВЕТ И АТМОСФЕРА
(список с тире, как выставить свет, отражатели, учесть время суток)

⚙️ НАСТРОЙКИ КАМЕРЫ (ТЕХНИКА)
(список с тире, конкретные значения ISO, диафрагмы, выдержки, фокусного расстояния)

🎨 КОМПОЗИЦИЯ И РАКУРСЫ
(список с тире, какие приемы использовать, куда смотреть модели)

Сделай чек-лист максимально полезным и конкретным.

Ответ дай СТРОГО в формате JSON-объекта: {{"ideas": [{{"id": 1, "title": "...", "description": "..."}}], "checklist": "текст чек-листа с переносами строк"}}"""

        url = "https://api.giga.chat/v1/chat/completions"
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        payload = {
            "model": "GigaChat-2",
            "messages": [{"role": "user", "content": prompt}]
        }
        response = requests.post(url, headers=headers, json=payload, verify=False, timeout=60)
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        
        json_match = re.search(r'\{[\s\S]*\}', content)
        if json_match:
            raw_json = json_match.group(0)
            # Безопасно заменяем ### на жирный шрифт, не ломая JSON
            cleaned_json = raw_json.replace('###', '<b>').replace('\n', '\\n') 
            # Возвращаем обратно экранированные переносы для JSON, если нужно. 
            # Но проще просто убрать ###
            cleaned_json = raw_json.replace('###', '')
            return jsonify({"ideas": cleaned_json})
            
        return jsonify({"ideas": content})

    except Exception as e:
        print(f"Error ideas: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/generate_reference", methods=["POST"])
def generate_reference():
    try:
        idea_text = request.form.get("idea", "")
        location = request.form.get("location", "")
        time_of_day = request.form.get("time", "")
        weather = request.form.get("weather", "")
        shoot_type = request.form.get("shoot_type", "portrait")
        model_desc = request.form.get("model", "")
        props = request.form.get("props", "")

        token = get_access_token()

        prompt_draw = f"""Создай профессиональный коллаж из 4-6 фотографий (сетка 2 на 2 или 2 на 3) для модного журнала.
Модель: {model_desc}.
Локация: {location}. Время: {time_of_day}. Погода: {weather}.
Реквизит: {props}.
Общая концепция съемки: {idea_text}.

КРИТИЧЕСКИЕ ТРЕБОВАНИЯ К КОМПОЗИЦИИ И ПОЗАМ:
1. Коллаж должен состоять из РАЗНЫХ кадров, объединенных одной идеей.
2. Одежда и внешность модели должны быть ИДЕНТИЧНЫМИ на всех кадрах.
3. СТРОГО ЗАПРЕЩЕНЫ банальные статичные позы (просто стоять спереди, сзади или в профиль).
4. ИЗБЕГАЙ позы "обе руки подняты вверх".
5. Позы должны быть ДИНАМИЧНЫМИ и ЭМОЦИОНАЛЬНЫМИ. Используй разнообразные варианты:
   - Кадр 1: Активное движение (шаг, поворот, развевающаяся одежда).
   - Кадр 2: Эмоциональный крупный план (взгляд с вызовом, игра с волосами, ветер в лицо).
   - Кадр 3: Необычный ракурс (съемка снизу, модель сидит на корточках, облокотилась на парапет, лежит).
   - Кадр 4: Творческая жестикуляция (взгляд через плечо, взаимодействие с реквизитом или локацией, руки в карманах или на бедрах).
6. Стиль: Глянцевая фотография Vogue, высокое разрешение, идеальный свет, четкие детали."""

        url = "https://api.giga.chat/v1/chat/completions"
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        payload = {
            "model": "GigaChat-2",
            "messages": [{"role": "user", "content": prompt_draw}],
            "function_call": "auto"
        }
        
        response = requests.post(url, headers=headers, json=payload, verify=False, timeout=120)
        
        if response.status_code != 200:
            print(f"Draw error: {response.status_code} — {response.text}")
            return jsonify({"error": "Генерация изображений недоступна на вашем тарифе"}), 400

        content = response.json()["choices"][0]["message"]["content"]
        match = re.search(r'<img src="([^"]+)"', content)
        
        if not match:
            return jsonify({"error": "Модель не вернула изображение", "raw": content}), 400

        file_id = match.group(1)
        image_base64 = download_image(file_id, token)
        return jsonify({"image": image_base64})

    except Exception as e:
        print(f"Error draw: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)