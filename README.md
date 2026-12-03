# StyleShop — ЛР №8 (варіант 6)

Навчальний клієнт-серверний застосунок для обліку продажів інтернет-магазину одягу. FastAPI + SQLAlchemy + HTML/CSS/JavaScript. П'ять предметних таблиць: products, customers, orders, order_items, payments. Технічна таблиця schema_migrations не є бізнес-сутністю й не має публічного CRUD.

## 1. Локальний запуск на Windows (найпростіше)

Розпакуйте архів і відкрийте саме папку StyleShop_Lab8 у VS Code (File → Open Folder). Terminal → New Terminal. Перевірте Python 3.11+.

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Активація середовища не потрібна. Перша інсталяція залежностей потребує інтернету. Відкрийте http://127.0.0.1:8000/ у браузері. Логін `admin`, пароль `StyleShopDemo123!` (тільки навчальні дані). Swagger: http://127.0.0.1:8000/docs. Перевірка підключення: http://127.0.0.1:8000/api/health. За замовчуванням створиться `styleshop.db` (SQLite); дані зберігаються між запусками. Ctrl+C у терміналі зупиняє сервер.

Linux/macOS: замініть `.\.venv\Scripts\python.exe` на `.venv/bin/python`, для створення venv за потреби використайте `python3`.

## 2. PostgreSQL через Docker (рекомендований методичкою стек)

Встановіть Docker Desktop, запустіть його та переконайтеся, що `docker compose version` працює. Зупиніть локальний сервер, щоб звільнити порт 8000. У корені проєкту:

```powershell
docker compose up --build
```

Відкрийте ті самі адреси. `/api/health` має повернути `{"status":"ok","database":"postgresql"}`. БД зберігається у томі pgdata. Для зупинки: `docker compose down` (дані зберігаються). Не додавайте `-v`, якщо потрібні дані. Для запуску з уже встановленим PostgreSQL створіть окрему порожню БД styleshop і задайте DATABASE_URL (див. приклад нижче).

```powershell
$env:DATABASE_URL = 'postgresql+psycopg://styleshop:YOUR_PASSWORD@localhost:5432/styleshop'
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Замість YOUR_PASSWORD використовуйте пароль окремого навчального користувача БД; спеціальні символи в URL потрібно percent-encode. Для повернення до SQLite: `Remove-Item Env:DATABASE_URL`.

**Статус перевірки:** API, SQL-міграція, seed і тести перевірені в SQLite. PostgreSQL/Docker налаштовані, але не запускалися в середовищі підготовки. Браузерна перевірка обмежена політикою середовища (локальні URL заблоковані); JavaScript пройшов синтаксичну перевірку, HTTP-сервер та API перевірені окремо. Відкриття UI і PostgreSQL потрібно підтвердити на своєму ПК.

## 3. Демонстрація у браузері

1. Увійдіть як admin. Відкрийте вкладку «Товари»: є 4 демонстраційні позиції.
2. Натисніть «+ Додати запис», введіть Тестова куртка, M, 1500, 3. Збережіть.
3. Знайдіть куртку через пошук, редагуйте залишок на 5, потім видаліть цей тестовий товар. Підтвердьте видалення.
4. Перегляньте «Клієнти», «Замовлення», «Позиції замовлень», «Платежі». У кожній вкладці є CRUD; у замовленнях і платежах — фільтр статусу. Пагінація по 5 записів.
5. Для створення пов'язаного запису спочатку створіть клієнта/товар, потім замовлення, потім його позицію та платіж. Видаляйте у зворотному порядку. Пов'язані записи захищено від видалення (409).
6. Вийдіть із системи. Зробіть власні скриншоти (Win+Shift+S), якщо потрібні для захисту.

## 4. API

`POST /api/login` з JSON `{"username":"admin","password":"StyleShopDemo123!"}` повертає `access_token`, `token_type`, `expires_in` (секунди). В Swagger натисніть Authorize й вставте саме значення access_token без слова Bearer. Інші клієнти передають `Authorization: Bearer <token>`.

Для кожної сутності `products`, `customers`, `orders`, `order_items`, `payments`:

| Метод | URL | Дія |
|---|---|---|
| GET | /api/{resource}?q=&page=1&limit=10 | Список, пошук, пагінація (status для orders/payments) |
| GET | /api/{resource}/{id} | Один запис |
| POST | /api/{resource} | Створення (201) |
| PUT | /api/{resource}/{id} | Повна заміна полів |
| DELETE | /api/{resource}/{id} | Видалення |

Приклади тіл POST/PUT (ідентифікатори потрібно підставляти фактичні):

```json
{"name":"Тестова куртка","size":"M","price_uah":1500,"stock":3}
{"full_name":"Тестовий клієнт","email":"test@example.test"}
{"customer_id":1,"status":"New","address":"Навчальна адреса"}
{"order_id":1,"product_id":3,"quantity":1,"unit_price_uah":1199}
{"order_id":1,"amount_uah":1199,"method":"Cash","status":"Pending"}
```

Це п'ять незалежних прикладів JSON для різних маршрутів, не один JSON-документ. У seed певні пари order/product вже зайняті; для повної демонстрації створіть нове замовлення.

PowerShell, якщо сервер запущено:

```powershell
$login = Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8000/api/login' -ContentType 'application/json' -Body '{"username":"admin","password":"StyleShopDemo123!"}'
$headers = @{ Authorization = "Bearer $($login.access_token)" }
Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/products?page=1&limit=2' -Headers $headers | ConvertTo-Json -Depth 5
```

Коди: 200/201 — успіх; 401 — недійсний токен; 404 — запис відсутній; 409 — конфлікт цілісності; 422 — помилка валідації; 400 — некоректний фільтр статусу; 500 — непередбачена серверна помилка. `POST /api/logout` відкликає токен. `GET /api/health` публічний.

## 5. Тести

Відкрийте другий термінал у тій же папці:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s backend/tests -v
```

П'ять інтеграційних тестів використовують тимчасову SQLite БД (ваші записи не змінюються). Фактичні результати — docs/verification.txt. Тести охоплюють всі 5 CRUD ресурсів, вхід/вихід, обмеження, валідацію, seed, пошук/пагінацію та OpenAPI.

## 6. Git та командна робота

Архів містить демонстраційну локальну Git-історію. Коміти створено з нейтральним авторством StyleShop Demo, а не від імені реальних членів команди. Перевірте `git status`, `git branch`, `git log --oneline --graph --all`. Командні ролі у звіті — запропонований розподіл; заповніть імена та фактичні внески. Якщо працюєте самостійно, узгодьте це з викладачем і зазначте у звіті.

За потреби публікації створіть порожній репозиторій GitHub `lab8-styleshop`, без README. Перед публікацією перевірте, чи немає приватних даних. У терміналі:

```powershell
git config user.name "Ваше ім'я"
git config user.email "Ваша GitHub noreply адреса"
git remote add origin https://github.com/YOUR-LOGIN/lab8-styleshop.git
git push -u origin main
git push origin --all
```

Якщо змінювали звіт/код, спочатку `git add` потрібних файлів та `git commit -m "docs: update lab information"`. Не додавайте .venv, .db, справжні паролі, приватні дані.

## 7. Структура та обмеження

- backend/main.py — API і авторизація, backend/db.py — міграції/seed; backend/migrations — SQL для обох СУБД; backend/tests — 5 тестів.
- frontend — клієнт, що використовує REST API через fetch; docs — ER-діаграма, результати тестування, сценарій демонстрації.
- Dockerfile, docker-compose.yml — контейнеризація; requirements.txt — залежності.
- Модель ЛР №8 спрощує ЛР №5: розмір збережено в товарі, окремі категорії/кошики не входять до цього адміністративного модуля; додано payments. Міграції не імпортують стару БД.
- Один навчальний обліковий запис менеджера; немає самореєстрації, ролей на рівні API та справжнього платіжного шлюзу. Токен зберігається в пам'яті процесу 8 годин і відкликається при виході/перезапуску; у браузері — sessionStorage. ADMIN_USERNAME і ADMIN_PASSWORD можна задавати змінними середовища; стандартні дані лише для localhost. Для реального розгортання потрібні HTTPS, хешовані облікові записи, RBAC, захист сесій, rate limits, аудит та резервне копіювання.
- Ціни — цілі гривні. Залишки ведуться вручну; автоматичне резервування, звірка платежів із сумою замовлення, доставка й повернення поза межами цієї реалізації. SQLite-пошук за регістром Unicode залежить від стандартної колації. Не стверджуємо продуктивність під навантаженням.

Swagger UI може потребувати інтернету для завантаження статичних ресурсів із CDN; локальний JSON OpenAPI доступний без CDN за /openapi.json.
