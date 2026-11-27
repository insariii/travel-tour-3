
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

tours = [
    {
        "id": 1,
        "title": "Мальдивы",
        "description": "Отдых на красивых пляжах с чистой водой и белым песком.",
        "country": "Мальдивы",
        "duration": "7 дней",
        "price": "120000",
        "image": "https://images.unsplash.com/photo-1514282401047-d79a71a590e8?w=600"
    },
    {
        "id": 2,
        "title": "Париж",
        "description": "Экскурсионный тур по красивому городу Парижу.",
        "country": "Франция",
        "duration": "5 дней",
        "price": "85000",
        "image": "https://images.unsplash.com/photo-1502602898657-3e91760cbb34?w=600"
    },
    {
        "id": 3,
        "title": "Анталия",
        "description": "Отдых в комфортабельном отеле на берегу моря.",
        "country": "Турция",
        "duration": "10 дней",
        "price": "95000",
        "image": "https://images.unsplash.com/photo-1516483638261-f4dbaf036963?w=600"
    }
]


# Главная страница и поиск туров
@app.route("/")
def index():
    search_query = request.args.get("q", "").strip().lower()

    filtered_tours = []

    for tour in tours:
        if (search_query in tour["title"].lower()
                or search_query in tour["country"].lower()):
            filtered_tours.append(tour)

    return render_template(
        "index.html",
        tours=filtered_tours,
        search_query=search_query
    )


# Подробная информация о туре
@app.route("/tours/<int:tour_id>")
def detail(tour_id):
    tour = None

    for item in tours:
        if item["id"] == tour_id:
            tour = item
            break

    if tour is None:
        return "Тур не найден", 404

    return render_template("detail.html", tour=tour)


# Добавление нового тура
@app.route("/tours/add", methods=["GET", "POST"])
def add_tour():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        country = request.form.get("country", "").strip()
        duration = request.form.get("duration", "").strip()
        price = request.form.get("price", "").strip()

        errors = []

        if not title:
            errors.append("Введите название тура")

        if not description:
            errors.append("Введите описание тура")

        if not country:
            errors.append("Введите страну")

        if not duration:
            errors.append("Введите продолжительность тура")

        if not price:
            errors.append("Введите цену")
        elif not price.isdigit():
            errors.append("Цена должна содержать только цифры")

        if errors:
            return render_template(
                "add.html",
                errors=errors,
                title=title,
                description=description,
                country=country,
                duration=duration,
                price=price
            )

        new_tour = {
            "id": max(tour["id"] for tour in tours) + 1,
            "title": title,
            "description": description,
            "country": country,
            "duration": duration,
            "price": price,
            "image": ""
        }

        tours.append(new_tour)

        return redirect(url_for("index"))

    return render_template("add.html")


# Редактирование тура
@app.route("/tours/<int:tour_id>/edit", methods=["GET", "POST"])
def edit_tour(tour_id):
    tour = None

    for item in tours:
        if item["id"] == tour_id:
            tour = item
            break

    if tour is None:
        return "Тур не найден", 404

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        country = request.form.get("country", "").strip()
        duration = request.form.get("duration", "").strip()
        price = request.form.get("price", "").strip()

        errors = []

        if not title:
            errors.append("Введите название тура")

        if not description:
            errors.append("Введите описание тура")

        if not country:
            errors.append("Введите страну")

        if not duration:
            errors.append("Введите продолжительность тура")

        if not price:
            errors.append("Введите цену")
        elif not price.isdigit():
            errors.append("Цена должна содержать только цифры")

        if errors:
            return render_template(
                "edit.html",
                tour=tour,
                errors=errors,
                title=title,
                description=description,
                country=country,
                duration=duration,
                price=price
            )

        tour["title"] = title
        tour["description"] = description
        tour["country"] = country
        tour["duration"] = duration
        tour["price"] = price

        return redirect(url_for("detail", tour_id=tour_id))

    return render_template("edit.html", tour=tour)


# Удаление тура
@app.route("/tours/<int:tour_id>/delete", methods=["POST"])
def delete_tour(tour_id):
    tour = None

    for item in tours:
        if item["id"] == tour_id:
            tour = item
            break

    if tour is None:
        return "Тур не найден", 404

    tours.remove(tour)

    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)
