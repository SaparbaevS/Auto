# Auto API — Система управления доступом (RBAC)

## Обзор

Проект реализует REST API на **FastAPI** с полноценной системой разграничения
прав доступа на основе модели **RBAC (Role-Based Access Control)**.

Каждый пользователь имеет одну или несколько **ролей**.  
Каждая роль имеет набор **разрешений** — разрешает или запрещает совершать
конкретное **действие** над конкретным **ресурсом**.

---

## Схема базы данных

```
┌──────────────────┐        ┌─────────────────┐        ┌───────────┐
│      users       │──────<│   user_roles    │>───────│   roles   │
├──────────────────┤        └─────────────────┘        ├───────────┤
│ id (UUID, PK)    │                                   │ id        │
│ first_name       │                                   │ name      │
│ last_name        │                                   │ description│
│ patronymic       │                                   └─────┬─────┘
│ email (unique)   │                                         │
│ hashed_password  │                ┌────────────────────────▼──────────────────┐
│ is_active        │                │               permissions                 │
│ deleted_at       │                ├───────────────────────────────────────────┤
│ created_at       │                │ id (UUID, PK)                             │
│ updated_at       │                │ role_id     → roles.id                    │
└──────────────────┘                │ resource_id → resources.id                │
                                    │ action_id   → actions.id                  │
┌──────────────────┐                │ is_allowed (bool)                         │
│  refresh_tokens  │                │ UNIQUE(role_id, resource_id, action_id)   │
├──────────────────┤                └──────────┬──────────────┬─────────────────┘
│ id (UUID, PK)    │                           │              │
│ user_id → users  │          ┌────────────────▼──┐  ┌────────▼──────┐
│ token_hash       │          │    resources      │  │    actions    │
│ expires_at       │          ├───────────────────┤  ├───────────────┤
│ revoked_at       │          │ id (UUID, PK)     │  │ id (UUID, PK) │
│ created_at       │          │ name (unique)     │  │ name (unique) │
└──────────────────┘          │ description       │  │ description   │
                              └───────────────────┘  └───────────────┘
```

### Описание таблиц

| Таблица | Назначение |
|---|---|
| `users` | Учётные записи пользователей |
| `roles` | Роли в системе (admin, moderator, user) |
| `user_roles` | Связь M:M пользователей и ролей |
| `resources` | Ресурсы, к которым регулируется доступ |
| `actions` | Допустимые действия над ресурсами |
| `permissions` | Правила: роль + ресурс + действие = разрешено/запрещено |
| `refresh_tokens` | JWT refresh-токены для управления сессиями |

---

## Роли

| Роль | Описание |
|---|---|
| `admin` | Полный доступ ко всем ресурсам и управление правами |
| `moderator` | Может видеть список пользователей, управлять контентом |
| `user` | Базовый доступ — только к своему профилю |

---

## Ресурсы и действия

**Ресурсы:**

| Ресурс | Описание |
|---|---|
| `own_profile` | Собственный профиль пользователя |
| `user_list` | Список всех пользователей (для администрирования) |
| `role_management` | Управление ролями, ресурсами, действиями, правами |
| `admin_panel` | Административная панель |

**Действия:** `read`, `create`, `update`, `delete`

---

## Матрица прав доступа

| Роль | Ресурс | Действие | Разрешено |
|---|---|---|---|
| user | own_profile | read | ✅ |
| user | own_profile | update | ✅ |
| user | own_profile | delete | ✅ |
| user | user_list | read | ❌ |
| moderator | own_profile | read | ✅ |
| moderator | own_profile | update | ✅ |
| moderator | own_profile | delete | ✅ |
| moderator | user_list | read | ✅ |
| moderator | role_management | read | ❌ |
| moderator | role_management | update | ❌ |
| admin | own_profile | read | ✅ |
| admin | own_profile | update | ✅ |
| admin | own_profile | delete | ✅ |
| admin | user_list | read | ✅ |
| admin | user_list | update | ✅ |
| admin | user_list | delete | ✅ |
| admin | role_management | read | ✅ |
| admin | role_management | create | ✅ |
| admin | role_management | update | ✅ |
| admin | role_management | delete | ✅ |
| admin | admin_panel | read | ✅ |
| admin | admin_panel | update | ✅ |

---

## Тестовые учётные записи

Создаются автоматически при первом запуске приложения.

| Email | Пароль | Роль |
|---|---|---|
| `admin@test.com` | `Admin1234!` | admin |
| `moderator@test.com` | `Moder1234!` | moderator |
| `user@test.com` | `User1234!` | user |

---

## API эндпоинты

### Аутентификация `/auth`

| Метод | Путь | Описание | Авторизация |
|---|---|---|---|
| POST | `/auth/register` | Регистрация | — |
| POST | `/auth/login` | Вход, получение токенов | — |
| POST | `/auth/logout` | Выход, отзыв refresh-токена | — |
| POST | `/auth/refresh` | Обновление access-токена | — |

### Профиль `/users`

| Метод | Путь | Ресурс + действие | Описание |
|---|---|---|---|
| GET | `/users/me` | own_profile + read | Получить свой профиль |
| PUT | `/users/me` | own_profile + update | Обновить профиль |
| DELETE | `/users/me` | own_profile + delete | Мягкое удаление аккаунта |

### Администрирование `/admin` (только для admin)

| Метод | Путь | Ресурс + действие | Описание |
|---|---|---|---|
| GET | `/admin/users` | user_list + read | Список всех пользователей |
| POST | `/admin/users/{id}/roles` | role_management + update | Назначить роль пользователю |
| DELETE | `/admin/users/{id}/roles/{role_id}` | role_management + update | Снять роль |
| GET | `/admin/roles` | role_management + read | Список ролей |
| POST | `/admin/roles` | role_management + create | Создать роль |
| DELETE | `/admin/roles/{id}` | role_management + delete | Удалить роль |
| GET | `/admin/resources` | role_management + read | Список ресурсов |
| POST | `/admin/resources` | role_management + create | Создать ресурс |
| DELETE | `/admin/resources/{id}` | role_management + delete | Удалить ресурс |
| GET | `/admin/actions` | role_management + read | Список действий |
| POST | `/admin/actions` | role_management + create | Создать действие |
| DELETE | `/admin/actions/{id}` | role_management + delete | Удалить действие |
| GET | `/admin/permissions` | role_management + read | Список правил доступа |
| POST | `/admin/permissions` | role_management + create | Создать правило |
| PUT | `/admin/permissions/{id}` | role_management + update | Изменить правило |
| DELETE | `/admin/permissions/{id}` | role_management + delete | Удалить правило |

---

## Логика проверки доступа

```
Входящий запрос
       │
       ▼
  Есть Bearer токен?
  ├── НЕТ  → 401 Unauthorized
  └── ДА
       │
       ▼
  Токен валиден? (подпись, срок)
  ├── НЕТ  → 401 Unauthorized
  └── ДА
       │
       ▼
  Пользователь активен (is_active=True)?
  ├── НЕТ  → 401 Unauthorized
  └── ДА
       │
       ▼
  Роль пользователя имеет разрешение на ресурс + действие?
  ├── НЕТ  → 403 Forbidden
  └── ДА   → 200 OK, выдаём данные
```

---

## Аутентификация через JWT

- **Access token** — короткоживущий (30 мин по умолчанию), содержит `user_id` и `roles`
- **Refresh token** — долгоживущий (30 дней), хранится в БД в виде SHA-256 хэша
- При logout refresh-токен отзывается (`revoked_at = now()`)
- При мягком удалении аккаунта все refresh-токены отзываются

---

## Запуск

```bash
# 1. Скопировать конфиг
cp .env.template .env
# Заполнить .env своими значениями

# 2. Обновить lock-файл (если добавлены зависимости)
poetry lock

# 3. Запустить
docker-compose up --build
```

Swagger UI: `http://localhost:8000/docs`
