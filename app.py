from cs50 import SQL
from flask import Flask, render_template, request, redirect, session
from helpers import updateElo
import os
import random

# Configure application
app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.config["SECRET_KEY"] = "your-secret-key-change-this"  # Важно для сессий

# Configure CS50 Library to use SQLite database
db = SQL("sqlite:///database.db")

# Функция для сброса ELO при запуске
def reset_elos():
    """Сбрасывает ELO всех записей к 1000 и гарантирует нужное количество записей"""
    # Получаем количество изображений
    image_count = len(os.listdir("static/images"))
    
    # Получаем текущее количество записей в базе
    current_count = db.execute("SELECT COUNT(*) as count FROM girls")[0]['count']
    
    # Если записей нет или меньше чем изображений - создаем новые
    if current_count == 0:
        for i in range(image_count):
            db.execute("INSERT INTO girls (elo) VALUES (1000)")
    else:
        # Сбрасываем ELO всех существующих записей к 1000
        db.execute("UPDATE girls SET elo = 1000")
        
        # Если изображений больше чем записей - добавляем недостающие
        if image_count > current_count:
            for i in range(current_count, image_count):
                db.execute("INSERT INTO girls (elo) VALUES (1000)")
    
    print(f"ELO сброшены до 1000 для {max(image_count, current_count)} записей")

# Вызываем функцию сброса при импорте модуля
reset_elos()

# CONSTANTS
MAX_ID = db.execute("SELECT COUNT(id) as counter FROM girls")[0]["counter"]

def get_random_girls():
    """Получает двух случайных разных девушек из базы"""
    all_girls = db.execute("SELECT id, elo FROM girls")
    if len(all_girls) < 2:
        return None, None
    return random.sample(all_girls, 2)

# On load redirect to battle
@app.route("/", methods=["GET", "POST"])
def battle():
    girls = db.execute("SELECT id, elo FROM girls ORDER BY elo DESC")

    # Initialize session for current pair if not exists
    if "current_pair" not in session:
        girl1, girl2 = get_random_girls()
        if girl1 and girl2:
            session["current_pair"] = [girl1["id"], girl2["id"]]
        else:
            return "Недостаточно записей в базе данных", 400

    if request.method == "GET":
        # Use the stored pair from session
        id1, id2 = session["current_pair"]
        
        # Validate IDs
        if not (1 <= id1 <= MAX_ID) or not (1 <= id2 <= MAX_ID) or id1 == id2:
            # Generate new pair if current is invalid
            girl1, girl2 = get_random_girls()
            if girl1 and girl2:
                session["current_pair"] = [girl1["id"], girl2["id"]]
                id1, id2 = girl1["id"], girl2["id"]
            else:
                return "Ошибка базы данных", 400

        # Query database for girls
        try:
            girl1 = db.execute("SELECT id, elo FROM girls WHERE id = ?", id1)[0]
            girl2 = db.execute("SELECT id, elo FROM girls WHERE id = ?", id2)[0]
        except IndexError:
            # Regenerate pair if girls not found
            girl1, girl2 = get_random_girls()
            if girl1 and girl2:
                session["current_pair"] = [girl1["id"], girl2["id"]]
                girl1, girl2 = girl1, girl2
            else:
                return "Ошибка базы данных", 400

        return render_template("battle.html", MAX_ID=MAX_ID, girl1=girl1, girl2=girl2, girls=girls)

    else:
        # If ELO change request (winner/loser selection)
        if request.form.get("winner") is not None and request.form.get("loser") is not None:

            # Get IDs
            winnerID = request.form.get("winner")
            loserID = request.form.get("loser")

            # Validate IDs
            if not winnerID in [str(x) for x in range(1, MAX_ID + 1)] or not loserID in [str(x) for x in range(1, MAX_ID + 1)] or winnerID == loserID:
                return redirect("/")          

            # Update elo
            updateElo(winnerID, loserID, db)

            # Generate new pair after battle
            girl1, girl2 = get_random_girls()
            if girl1 and girl2:
                session["current_pair"] = [girl1["id"], girl2["id"]]

            return redirect("/")

        # If new pair request (via button or other method)
        elif request.form.get("new_pair") is not None:
            # Generate new random pair
            girl1, girl2 = get_random_girls()
            if girl1 and girl2:
                session["current_pair"] = [girl1["id"], girl2["id"]]
            
            return redirect("/")

        else:
            # Keep the current pair
            return redirect("/")

@app.route("/new-pair")
def new_pair():
    """Ручка для генерации новой пары без выбора победителя"""
    girl1, girl2 = get_random_girls()
    if girl1 and girl2:
        session["current_pair"] = [girl1["id"], girl2["id"]]
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)