# Система прокату автомобілів

Навчальний вебзастосунок для керування автопарком, заявками на оренду,
видачею та поверненням автомобілів, фінансовими операціями й звітами.

## Можливості

### Клієнт

- зареєструватися та увійти до системи;
- переглядати каталог, фільтрувати автомобілі за типом і доступністю;
- вибрати дати оренди та переглянути попередній розрахунок вартості;
- створити заявку й переглядати власні угоди, застави та штрафи.

### Адміністратор

- додавати, повністю редагувати й видаляти автомобілі (марка, модель, тип,
  рік, власна вартість, тариф, застава та статус);
- переглядати дані клієнтів і історію угод кожного клієнта;
- керувати заявками: видавати автомобіль і приймати його повернення;
- вказувати пошкодження та суму відповідного штрафу;
- переглядати звіти про зайнятість автопарку та фінансові показники.

Вартість оренди залежить від добової ціни, року випуску автомобіля та терміну.
За прострочення нараховується пеня. Застава обліковується окремо від виручки
та повертається клієнту після повернення автомобіля.

## Технології та структура

- **Frontend:** React.
- **Backend:** FastAPI, SQLAlchemy, Pydantic.
- **База даних:** SQLite у локальному запуску.
- **API:** REST; інтерактивна документація доступна у Swagger UI.

Основні директорії:

```text
backend/
├── api/             # REST-маршрути й залежності FastAPI
├── application/     # сценарії використання та бізнес-сервіси
├── domain/          # правила предметної області та патерни
├── infrastructure/  # репозиторії SQLAlchemy
├── tests/           # backend-тести
├── main.py
└── requirements.txt
frontend/
└── src/
    ├── api/         # HTTP-клієнт
    ├── components/
    └── pages/       # каталог, угоди, адмінпанель, звіти
docs/uml/             # UML-діаграми PlantUML
```

У проєкті застосовано **Strategy** для ціноутворення, **Decorator** для штрафів,
**State** для життєвого циклу угоди, **Observer** для фінансового журналу та
статусу автомобіля, а також **Repository**, **Factory**, **Specification** і
**Unit of Work**.

## Локальний запуск на Windows

Потрібні Python 3.11, Node.js і npm. Запустіть backend та frontend у двох
окремих PowerShell-терміналах.

### Backend

```powershell
cd C:\Users\admin\Desktop\iot-kursach\backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
$env:CAR_RENTAL_SECRET_KEY = (python -c "import secrets; print(secrets.token_urlsafe(32))")
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Після запуску:

- API: <http://127.0.0.1:8000>
- Swagger UI: <http://127.0.0.1:8000/docs>

Секретний ключ токенів зберігається лише в поточному середовищі PowerShell.
Якщо згенерувати новий ключ після перезапуску, потрібно буде увійти до системи
повторно.

### Frontend

```powershell
cd C:\Users\admin\Desktop\iot-kursach\frontend
npm install
npm start
```

Застосунок відкриється на <http://localhost:3000>. API-клієнт налаштований на
`http://localhost:8000/api`.

### Тестові облікові записи

У режимі розробки база автоматично наповнюється демонстраційними даними:

| Роль | Email | Пароль |
| --- | --- | --- |
| Адміністратор | `admin@rent.local` | `admin123` |
| Клієнт | `ivan@example.com` | `client123` |
| Клієнт | `maria@example.com` | `client123` |

Ці облікові дані призначені лише для локальної демонстрації.

## Тестування

Запустіть backend-тести з активованим `.venv`:

```powershell
cd C:\Users\admin\Desktop\iot-kursach\backend
.\.venv\Scripts\Activate.ps1
python -m pytest tests -q
```

Тести використовують тимчасові SQLite-бази й не змінюють локальну
демонстраційну базу.

Frontend-тести:

```powershell
cd C:\Users\admin\Desktop\iot-kursach\frontend
npm test -- --watchAll=false
```

## UML-діаграми

- [Use Case діаграма](docs/uml/use-case-diagram.puml)
- [Діаграма класів](docs/uml/class-diagram.puml)
- [Послідовність видачі автомобіля](docs/uml/issue-sequence.puml)
- [Послідовність повернення автомобіля](docs/uml/return-sequence.puml)

## Налаштування production-режиму

Перед запуском у production задайте `APP_ENV=production` і постійний
`CAR_RENTAL_SECRET_KEY`. Під час ініціалізації порожньої бази також потрібно
задати `CAR_RENTAL_ADMIN_PASSWORD` — пароль адміністратора довжиною щонайменше
12 символів. У production автоматично створюється лише адміністратор, без
демонстраційних клієнтів і автомобілів.
