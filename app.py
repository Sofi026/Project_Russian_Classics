import json
import os
from datetime import datetime
from flask import Flask, render_template, request, session, redirect, url_for
from data import QUESTIONS

app = Flask(__name__)
app.secret_key = 'super_secret_key_for_quiz' 

# Файл для сохранения истории попыток
PROGRESS_FILE = 'progress.json'

def load_progress():
    """Загружает историю попыток из файла."""
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_progress(history):
    """Сохраняет историю в файл (оставляет только последние 3 попытки)."""
    # Оставляем только 3 последние попытки
    history = history[-3:]
    with open(PROGRESS_FILE, 'w', encoding='utf-8') as f:
        json.dump(history, f, ensure_ascii=False, indent=4)

@app.route("/")
def index():
    """Главная страница."""
    session.clear() 
    return render_template("index.html")

@app.route("/app", methods=["GET", "POST"])
def quiz():
    """Основной экран викторины."""
    
    if 'q_index' not in session:
        session['q_index'] = 0
        session['score'] = 0
        session['user_answers'] = [] # Сохраняем ответы пользователя

    current_index = session['q_index']

    # Если вопросы закончились, сохраняем результат и идем на страницу прогресса
    if current_index >= len(QUESTIONS):
        # Собираем данные о попытке
        score = session.get('score', 0)
        user_answers = session.get('user_answers', [])
        
        # Загружаем текущую историю и добавляем новую попытку
        history = load_progress()
        new_attempt = {
            "date": datetime.now().strftime("%d.%m.%Y %H:%M"),
            "score": score,
            "total": len(QUESTIONS),
            "answers": user_answers # Сохраняем ответы для разбора
        }
        history.append(new_attempt)
        save_progress(history)
        
        # Очищаем сессию для новой игры, но оставляем результат для страницы /progress
        session.pop('q_index', None)
        session.pop('user_answers', None)
        session['last_score'] = score 
        
        return redirect(url_for('progress'))

    current_question = QUESTIONS[current_index]

    if request.method == "POST":
        selected_option = request.form.get("option")

        if selected_option is not None:
            selected_opt_int = int(selected_option)
            
            # Проверяем, правильный ли ответ
            is_correct = (selected_opt_int == current_question['correct'])
            if is_correct:
                session['score'] += 1
            
            # Сохраняем ответ пользователя для истории
            user_answers = session.get('user_answers', [])
            user_answers.append({
                "question_id": current_question['id'],
                "question_text": current_question['question'],
                "user_choice": current_question['options'][selected_opt_int],
                "correct_choice": current_question['options'][current_question['correct']],
                "is_correct": is_correct
            })
            session['user_answers'] = user_answers
            
            session['q_index'] += 1
            return redirect(url_for('quiz'))

    return render_template("app.html", question=current_question, q_number=current_index + 1, total=len(QUESTIONS))


@app.route("/progress")
def progress():
    """Страница прогресса/результатов."""
    history = load_progress()
    
    # Если истории нет, показываем пустую страницу
    if not history:
        return render_template("progress.html", history=[], no_attempts=True)

    # Берем последнюю попытку для подробного разбора
    last_attempt = history[-1]
    
    return render_template("progress.html", history=history, last_attempt=last_attempt, no_attempts=False)


if __name__ == "__main__":
    # Render передает порт через переменную окружения PORT
    # Мы явно указываем host="0.0.0.0", чтобы приложение было доступно снаружи
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
