from models import Movietop
from fastapi import FastAPI, Form, Request, File, UploadFile, HTTPException, Depends
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import uuid
from datetime import datetime, timedelta
import os
import jwt
from jwt import PyJWTError

app = FastAPI()

os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

SECRET_KEY = "fdpkfdjdshiodsufoudsuyshdss"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

security = HTTPBearer()
sessions = {}
users = {"admin": "password1234", "root": "password1234"}
user_login_history = {"admin": [], "user": []}

movies = [
    Movietop(
        name="Начало",
        id=1,
        cost=160000000,
        director="Christopher Nolan",
        is_oscar_winner=True,
    ),
    Movietop(
        name="Крестная мама",
        id=2,
        cost=6000000,
        director="Фрэнсис Форд Коппола",
        is_oscar_winner=True,
    ),
    Movietop(
        name="Побег из Брянска",
        id=3,
        cost=25000000,
        director="Фрэнк Дарабонт",
        is_oscar_winner=False,
    ),
    Movietop(
        name="Темный Господин",
        id=4,
        cost=185000000,
        director="Кристофер Нолан",
        is_oscar_winner=True,
    ),
    Movietop(
        name="Форрест",
        id=5,
        cost=55000000,
        director="Роберт Земекис",
        is_oscar_winner=True,
    ),
    Movietop(
        name="Вектор",
        id=6,
        cost=63000000,
        director="Братья Вачовски",
        is_oscar_winner=True,
    ),
    Movietop(
        name="Список Майншилда",
        id=7,
        cost=22000000,
        director="Steven Spilberg",
        is_oscar_winner=True,
    ),
    Movietop(
        name="Паразиты",
        id=8,
        cost=11400000,
        director="Пон Чжун Хо",
        is_oscar_winner=True,
    ),
    Movietop(
        name="Бойцовский гит",
        id=9,
        cost=63000000,
        director="Дэвид Финчер",
        is_oscar_winner=False,
    ),
    Movietop(
        name="Красная книга",
        id=10,
        cost=23000000,
        director="Питер Фаррелли",
        is_oscar_winner=True,
    ),
]


def create_jwt_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def verify_jwt_token(token: str):
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except PyJWTError:
        return None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    payload = verify_jwt_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    return payload


def check_auth(request):
    token = request.cookies.get("session_token")
    if not token or token not in sessions:
        return False
    if datetime.now() > sessions[token]["expires"]:
        del sessions[token]
        return False
    sessions[token]["expires"] = datetime.now() + timedelta(minutes=2)
    return True


def add_login_history(username: str, login_type: str = "cookie"):
    login_record = {
        "timestamp": datetime.now().isoformat(),
        "type": login_type,
        "ip": "127.0.0.1",
    }
    if username in user_login_history:
        user_login_history[username].append(login_record)
        if len(user_login_history[username]) > 10:
            user_login_history[username] = user_login_history[username][-10:]
    else:
        user_login_history[username] = [login_record]


def find_movie_by_id(movie_id: int):
    return next((m for m in movies if m.id == movie_id), None)


def find_movie_by_name(movie_name: str):
    return next((m for m in movies if m.name.lower() == movie_name.lower()), None)


@app.get("/")
def main():
    return HTMLResponse(
        """
    <h1>Main page</h1>
    <a href="/login">Войти (Cookie)</a>  
    <a href="/jwt-login">Войти (JWT)</a> 
    <a href="/movies">Фильмы</a>
    <a href="/upload">Загрузить файлы</a>
        <a href="/search">Поиск фильма</a> 
    <a href="/add-movie">Добавить фильм (Cookie)</a> 
    <a href="/add-film">Добавить фильм (JWT)</a> 
    <a href="/user">Профиль (Cookie)</a> 
    <a href="/login-history">История входов</a>
    """
    )


@app.get("/movietop/{movie_name}")
def get_movie_by_name(movie_name: str):
    if movie := find_movie_by_name(movie_name):
        return movie.dict()
    raise HTTPException(status_code=404, detail="Фильм не найден")


@app.get("/login")
def login_page():
    return HTMLResponse(
        """
    <form method="post">
        <input type="text" name="username" placeholder="Логин" required><br>
        <input type="password" name="password" placeholder="Пароль" required><br>
        <button>Войти (Cookie сессия)</button>
    </form>
    <p>Логины: "admin": "password1234", "root": "password1234"</p>
    """
    )


@app.post("/login")
def login(username: str = Form(...), password: str = Form(...)):
    if username in users and users[username] == password:
        token = str(uuid.uuid4())
        sessions[token] = {
            "username": username,
            "created": datetime.now(),
            "expires": datetime.now() + timedelta(minutes=2),
        }
        add_login_history(username, "cookie")
        response = RedirectResponse("/movies", status_code=303)
        response.set_cookie("session_token", token, httponly=True)
        return response
    return HTMLResponse("Ошибка входа")


@app.get("/jwt-login")
def jwt_login_page():
    return HTMLResponse(
        """
    <h2>Вход через JWT</h2>
    <form method="post" action="/jwt-login">
        <input type="text" name="username" placeholder="Логин" required><br>
        <input type="password" name="password" placeholder="Пароль" required><br>
        <button>Войти (получить JWT токен)</button>
    </form>
    <p>Логины: "admin": "password1234", "root": "password1234"</p>
    """
    )


@app.post("/jwt-login")
def jwt_login(username: str = Form(...), password: str = Form(...)):
    if username in users and users[username] == password:
        add_login_history(username, "jwt")
        token = create_jwt_token({"sub": username, "username": username})
        return HTMLResponse(
            f"""
        <h2>Успешный вход!</h2>
        <p>Ваш JWT токен:</p>
        <textarea readonly style="width: 100%; height: 100px; margin: 10px 0;">{token}</textarea>
        <p>Используйте этот токен в заголовке Authorization: Bearer YOUR_TOKEN</p>
        <a href="/add-film">Добавить фильм с JWT</a> | 
        <a href="/">На главную</a>
        """
        )
    raise HTTPException(status_code=401, detail="Invalid credentials")


@app.get("/user")
def user_profile(request: Request):
    if not check_auth(request):
        return JSONResponse({"message": "Unauthorized"}, status_code=401)

    token = request.cookies.get("session_token")
    user_data = sessions[token]
    history = user_login_history.get(user_data["username"], [])

    return {
        "username": user_data["username"],
        "current_login_time": user_data["created"].isoformat(),
        "session_expires": user_data["expires"].isoformat(),
        "current_time": datetime.now().isoformat(),
        "login_history": history,
        "total_logins": len(history),
        "movies_count": len(movies),
    }


@app.get("/login-history")
def login_history_page(request: Request):
    if not check_auth(request):
        return RedirectResponse("/login")

    username = sessions[request.cookies.get("session_token")]["username"]
    history = user_login_history.get(username, [])

    history_html = (
        "".join(
            f"""<div style='border:1px solid #ddd; padding:10px; margin:5px;'>
            <strong>Вход #{len(history) - i + 1}</strong><br>
            <strong>Время:</strong> {login['timestamp']}<br>
            <strong>Тип:</strong> {login['type']}<br>
            <strong>IP:</strong> {login['ip']}
        </div>"""
            for i, login in enumerate(reversed(history), 1)
        )
        or "<p>История входов пуста</p>"
    )

    return HTMLResponse(
        f"""
    <h1>История входов пользователя {username}</h1>
    <p>Всего входов: {len(history)}</p>
    {history_html}
    <br>
    <a href="/user">Профиль</a> | 
    <a href="/movies">Фильмы</a> | 
    <a href="/">Главная</a>
    """
    )


@app.get("/movies")
def movies_page(request: Request):
    if not check_auth(request):
        return RedirectResponse("/login")

    movies_html = ""
    for movie in movies:
        cover_html = (
            f'<img src="/uploads/{movie.cover_image}" width="200" style="margin:10px;"><br>'
            if movie.cover_image and os.path.exists(f"uploads/{movie.cover_image}")
            else ""
        )
        desc_html = (
            f'<a href="/download/{movie.id}">Скачать описание</a>'
            if movie.description_file
            and os.path.exists(f"uploads/{movie.description_file}")
            else ""
        )

        movies_html += f"""
        <div style='border:8px solid #ccc; margin:40px; padding:40px;'>
            <h3>{movie.name}</h3>
            {cover_html}
            <p><strong>Режиссер:</strong> {movie.director}</p>
            <p><strong>Бюджет:</strong> ${movie.cost:,}</p>
            <p><strong>Оскар:</strong> {'Да' if movie.is_oscar_winner else 'Нет'}</p>
            <p><strong>ID:</strong> {movie.id}</p>
            {desc_html}
            <p><a href="/movietop/{movie.name}">JSON данные</a></p>
        </div>
        """

    return HTMLResponse(
        f"""
    <h1>Все фильмы</h1>
    <a href="/add-movie">Добавить фильм (Cookie)</a> | 
    <a href="/add-film">Добавить фильм (JWT)</a> | 
    <a href="/upload">Загрузить файлы</a> | 
    <a href="/search">Поиск</a> | 
    <a href="/user">Профиль</a> | 
    <a href="/login-history">История входов</a> | 
    <a href="/logout">Выйти</a>
    <br><br>
    {movies_html}
    """
    )


@app.get("/add-movie")
def add_movie_page(request: Request):
    if not check_auth(request):
        return RedirectResponse("/login")
    return HTMLResponse(
        """
    <h2>Добавить фильм (Cookie защита)</h2>
    <form method="post">
        Название: <input type="text" name="name" required><br>
        ID: <input type="number" name="id" required><br>
        Бюджет: <input type="number" name="cost" required><br>
        Режиссер: <input type="text" name="director" required><br>
        Оскар: 
        <select name="is_oscar_winner">
            <option value="true">Да</option>
            <option value="false">Нет</option>
        </select><br>
        <button>Добавить</button>
    </form>
    <a href="/movies">Назад к фильмам</a>
    """
    )


@app.post("/add-movie")
def add_movie(
    request: Request,
    name: str = Form(...),
    id: int = Form(...),
    cost: int = Form(...),
    director: str = Form(...),
    is_oscar_winner: bool = Form(...),
):
    if not check_auth(request):
        return RedirectResponse("/login")

    if find_movie_by_id(id):
        return HTMLResponse(
            "Фильм с таким ID уже существует<br><a href='/add-movie'>Назад</a>"
        )

    movies.append(
        Movietop(
            name=name,
            id=id,
            cost=cost,
            director=director,
            is_oscar_winner=is_oscar_winner,
        )
    )

    return HTMLResponse(
        f"""
    <h2>Фильм успешно добавлен!</h2>
    <p>Фильм '{name}' был добавлен в базу данных.</p>
    <a href="/movies">Посмотреть все фильмы</a> | 
    <a href="/add-movie">Добавить еще один фильм</a>
    """
    )


@app.get("/add-film")
def add_film_form():
    return HTMLResponse(
        """
    <h2>Добавить фильм (JWT защита)</h2>
    <p>Для доступа требуется JWT токен в заголовке Authorization</p>
    <form id="filmForm">
        Название: <input type="text" name="name" required><br>
        ID: <input type="number" name="id" required><br>
        Бюджет: <input type="number" name="cost" required><br>
        Режиссер: <input type="text" name="director" required><br>
        Оскар: 
        <select name="is_oscar_winner">
            <option value="true">Да</option>
            <option value="false">Нет</option>
        </select><br>
        <button type="button" onclick="addFilm()">Добавить фильм</button>
    </form>
    <div id="result" style="margin-top: 20px;"></div>
    <script>
    async function addFilm() {
        const token = prompt("Введите ваш JWT токен:");
        if (!token) return;
        const form = document.getElementById('filmForm');
        const formData = new FormData(form);
        const data = Object.fromEntries(formData.entries());
        if (!data.name || !data.id || !data.cost || !data.director) {
            document.getElementById('result').innerHTML = '<p style="color: red;">Все поля обязательны для заполнения!</p>';
            return;
        }
        try {
            const response = await fetch('/add-film', {
                method: 'POST',
                headers: {'Content-Type': 'application/json','Authorization': 'Bearer ' + token},
                body: JSON.stringify(data)
            });
            const result = await response.json();
            if (response.ok) {
                document.getElementById('result').innerHTML = '<p style="color: green;">Фильм успешно добавлен!</p>';
                form.reset();
            } else {
                document.getElementById('result').innerHTML = '<p style="color: red;">Ошибка: ' + result.detail + '</p>';
            }
        } catch (error) {
            document.getElementById('result').innerHTML = '<p style="color: red;">Ошибка сети</p>';
        }
    }
    </script>
    <a href="/movies">Назад к фильмам</a>
    """
    )


@app.post("/add-film")
async def add_film(film_data: dict, current_user: dict = Depends(get_current_user)):
    try:
        if not all(
            film_data.get(field) for field in ["name", "id", "cost", "director"]
        ):
            raise HTTPException(
                status_code=400, detail="Все поля обязательны для заполнения"
            )
        try:
            movie_id, cost = int(film_data["id"]), int(film_data["cost"])
        except (ValueError, TypeError):
            raise HTTPException(
                status_code=400, detail="ID и бюджет должны быть числами"
            )
        if find_movie_by_id(movie_id):
            raise HTTPException(
                status_code=400, detail="Фильм с таким ID уже существует"
            )
        new_movie = Movietop(
            name=film_data["name"].strip(),
            id=movie_id,
            cost=cost,
            director=film_data["director"].strip(),
            is_oscar_winner=film_data.get("is_oscar_winner", "false") == "true",
        )
        movies.append(new_movie)
        return {
            "message": f"Фильм '{film_data['name']}' успешно добавлен",
            "user": current_user["username"],
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=400, detail=f"Ошибка при добавлении фильма: {str(e)}"
        )


@app.get("/upload")
def upload_page(request: Request):
    if not check_auth(request):
        return RedirectResponse("/login")
    return HTMLResponse(
        """
    <h2>Загрузить файлы для фильма</h2>
    <form method="post" enctype="multipart/form-data">
        ID фильма: <input type="number" name="movie_id" required><br>
        Описание (.txt): <input type="file" name="description" accept=".txt"><br>
        Обложка: <input type="file" name="cover" accept="image/*"><br>
        <button>Загрузить</button>
    </form>
    <a href="/movies">Назад к фильмам</a>
    """
    )


@app.post("/upload")
async def upload_files(
    request: Request,
    movie_id: int = Form(...),
    description: UploadFile = File(None),
    cover: UploadFile = File(None),
):
    if not check_auth(request):
        return RedirectResponse("/login")
    if movie := find_movie_by_id(movie_id):
        if description and description.filename:
            desc_filename = f"desc_{movie_id}.txt"
            with open(f"uploads/{desc_filename}", "wb") as f:
                f.write(await description.read())
            movie.description_file = desc_filename
        if cover and cover.filename:
            cover_ext = os.path.splitext(cover.filename)[1]
            cover_filename = f"cover_{movie_id}{cover_ext}"
            with open(f"uploads/{cover_filename}", "wb") as f:
                f.write(await cover.read())
            movie.cover_image = cover_filename
        return HTMLResponse(
            f"Файлы загружены для фильма '{movie.name}'<br><a href='/movies'>Назад</a>"
        )
    return HTMLResponse("Фильм не найден")


@app.get("/download/{movie_id}")
def download_description(movie_id: int):
    if movie := find_movie_by_id(movie_id):
        if movie.description_file and os.path.exists(
            f"uploads/{movie.description_file}"
        ):
            return FileResponse(
                f"uploads/{movie.description_file}",
                filename=f"описание_{movie.name}.txt",
            )
    return HTMLResponse("Файл не найден")


@app.get("/search")
def search_page(request: Request):
    if not check_auth(request):
        return RedirectResponse("/login")
    return HTMLResponse(
        """
    <h2>Поиск фильма по названию</h2>
    <form method="post">
        Название: <input type="text" name="name" required>
        <button>Найти</button>
    </form>
    <a href="/movies">Назад к фильмам</a>
    """
    )


@app.post("/search")
def search_movie(request: Request, name: str = Form(...)):
    if not check_auth(request):
        return RedirectResponse("/login")
    if movie := find_movie_by_name(name):
        cover_html = (
            f'<img src="/uploads/{movie.cover_image}" width="200" style="margin:10px;"><br>'
            if movie.cover_image and os.path.exists(f"uploads/{movie.cover_image}")
            else ""
        )
        return HTMLResponse(
            f"""
        <h2>Найден фильм:</h2>
        <div style='border:1px solid #ccc; padding:10px; margin:10px;'>
            <h3>{movie.name}</h3>
            {cover_html}
            <p><strong>Режиссер:</strong> {movie.director}</p>
            <p><strong>Бюджет:</strong> ${movie.cost:,}</p>
            <p><strong>Оскар:</strong> {'Да' if movie.is_oscar_winner else 'Нет'}</p>
            <p><strong>ID:</strong> {movie.id}</p>
            <p><a href="/movietop/{movie.name}">JSON данные</a></p>
        </div>
        <a href="/search">Новый поиск</a> | 
        <a href="/movies">Все фильмы</a>
        """
        )
    return HTMLResponse(
        f"Фильм '{name}' не найден<br><a href='/search'>Попробовать снова</a>"
    )


@app.get("/logout")
def logout():
    response = RedirectResponse("/")
    response.delete_cookie("session_token")
    return response
