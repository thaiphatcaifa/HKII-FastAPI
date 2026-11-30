# SỐ LIỆU GỐC CỦA ĐỒ ÁN EduCenter (HKII, Nhóm 3)

Sinh tự động bằng `scripts/so_lieu.py` lúc 30/11/2026 20:53 từ chính mã nguồn. Không sửa tay: muốn đổi số thì sửa code rồi chạy lại script.
Mọi con số trong README, docs, Documentation, Installation Guide, User Guide và slide phải khớp file này (kiểm bằng `scripts/kiem_tra_so_lieu.py`).

## 1. Tóm tắt

| Chỉ số | Giá trị | Nguồn |
|---|---|---|
| Repo | https://github.com/thaiphatcaifa/HKII-FastAPI | |
| Số API (thao tác HTTP) | **66** | `/openapi.json`, không tính /docs, /redoc, /openapi.json |
| Số đường dẫn API | **50** | như trên |
| Số bảng CSDL | **13** | metadata của `backend/app/models.py` |
| Tổng số cột | **99** | như trên |
| Số migration Alembic | **6** | `backend/alembic/versions/` |
| Số test | **169** đạt / 169 test, 0 lỗi | `pytest`, chạy ngày 2026-11-30 |
| Độ phủ test | **98.07%** (làm tròn 98%), 2797 lệnh, thiếu 54 | `pytest-cov` |
| Số file test | **11** | `backend/tests/` |
| Số route giao diện | **12** | `frontend/src/App.jsx` |
| Số trang (pages) | **12** | `frontend/src/pages/` |
| Số thành phần (components) | **12** | `frontend/src/components/` |
| Số ảnh màn hình | **23** | `docs/images/` |

## 2. API theo nhóm (tag)

| Nhóm | Số API |
|---|---|
| tuition | 16 |
| ai | 10 |
| classes | 9 |
| users | 9 |
| scores | 5 |
| auth | 4 |
| coach | 4 |
| attendance | 3 |
| reports | 3 |
| notifications | 2 |
| system | 1 |
| **Tổng** | **66** |

Danh sách đầy đủ:

| # | Nhóm | Phương thức | Đường dẫn |
|---|---|---|---|
| 1 | ai | GET | `/ai/reviews` |
| 2 | ai | POST | `/ai/reviews` |
| 3 | ai | POST | `/ai/reviews/manual` |
| 4 | ai | PATCH | `/ai/reviews/{note_id}` |
| 5 | ai | DELETE | `/ai/reviews/{note_id}` |
| 6 | ai | POST | `/ai/reviews/{note_id}/publish` |
| 7 | ai | POST | `/ai/reviews/{note_id}/unpublish` |
| 8 | ai | GET | `/ai/risk` |
| 9 | ai | POST | `/ai/risk/advice` |
| 10 | ai | GET | `/ai/status` |
| 11 | attendance | GET | `/attendance` |
| 12 | attendance | POST | `/attendance/batch` |
| 13 | attendance | GET | `/attendance/summary/{student_id}` |
| 14 | auth | POST | `/auth/change-password` |
| 15 | auth | POST | `/auth/login` |
| 16 | auth | GET | `/auth/me` |
| 17 | auth | POST | `/auth/token` |
| 18 | classes | GET | `/classes` |
| 19 | classes | POST | `/classes` |
| 20 | classes | GET | `/classes/{class_id}` |
| 21 | classes | PUT | `/classes/{class_id}` |
| 22 | classes | PATCH | `/classes/{class_id}` |
| 23 | classes | DELETE | `/classes/{class_id}` |
| 24 | classes | GET | `/classes/{class_id}/students` |
| 25 | classes | POST | `/classes/{class_id}/students` |
| 26 | classes | DELETE | `/classes/{class_id}/students/{student_id}` |
| 27 | coach | POST | `/coach/feedback` |
| 28 | coach | GET | `/coach/history` |
| 29 | coach | GET | `/coach/progress` |
| 30 | coach | GET | `/coach/prompts` |
| 31 | notifications | GET | `/notifications/emails` |
| 32 | notifications | POST | `/notifications/teacher-digest` |
| 33 | reports | GET | `/reports/class/{class_id}/export.xlsx` |
| 34 | reports | GET | `/reports/class/{class_id}/summary` |
| 35 | reports | GET | `/reports/tuition/export.xlsx` |
| 36 | scores | GET | `/scores` |
| 37 | scores | POST | `/scores` |
| 38 | scores | GET | `/scores/student/{student_id}/summary` |
| 39 | scores | PATCH | `/scores/{score_id}` |
| 40 | scores | DELETE | `/scores/{score_id}` |
| 41 | system | GET | `/health` |
| 42 | tuition | GET | `/tuition` |
| 43 | tuition | POST | `/tuition` |
| 44 | tuition | GET | `/tuition/bank-notices` |
| 45 | tuition | POST | `/tuition/bank-notices` |
| 46 | tuition | POST | `/tuition/mark-overdue` |
| 47 | tuition | GET | `/tuition/prices` |
| 48 | tuition | PUT | `/tuition/prices/{class_id}` |
| 49 | tuition | GET | `/tuition/promos` |
| 50 | tuition | POST | `/tuition/promos` |
| 51 | tuition | PATCH | `/tuition/promos/{promo_id}` |
| 52 | tuition | GET | `/tuition/quote` |
| 53 | tuition | POST | `/tuition/reconcile` |
| 54 | tuition | GET | `/tuition/summary` |
| 55 | tuition | PATCH | `/tuition/{record_id}` |
| 56 | tuition | DELETE | `/tuition/{record_id}` |
| 57 | tuition | POST | `/tuition/{record_id}/pay` |
| 58 | users | GET | `/students` |
| 59 | users | GET | `/users` |
| 60 | users | POST | `/users` |
| 61 | users | POST | `/users/import` |
| 62 | users | GET | `/users/import/template` |
| 63 | users | GET | `/users/{parent_id}/children` |
| 64 | users | POST | `/users/{parent_id}/children` |
| 65 | users | GET | `/users/{user_id}` |
| 66 | users | PATCH | `/users/{user_id}` |

## 3. CSDL

| Bảng | Số cột |
|---|---|
| `users` | 10 |
| `parent_students` | 2 |
| `classes` | 6 |
| `enrollments` | 4 |
| `attendance` | 8 |
| `scores` | 9 |
| `tuition_records` | 12 |
| `payment_notices` | 7 |
| `email_outbox` | 10 |
| `course_prices` | 5 |
| `promo_codes` | 6 |
| `coach_sessions` | 9 |
| `ai_notes` | 11 |
| **13 bảng** | **99 cột** |

### `users`

| Cột | Kiểu | Khóa chính | Cho phép rỗng | Khóa ngoại |
|---|---|---|---|---|
| `id` | INTEGER | có | không |  |
| `username` | VARCHAR(64) |  | không |  |
| `full_name` | VARCHAR(120) |  | không |  |
| `email` | VARCHAR(254) |  | có |  |
| `password_hash` | VARCHAR(255) |  | không |  |
| `role` | VARCHAR(16) |  | không |  |
| `is_active` | BOOLEAN |  | không |  |
| `failed_attempts` | INTEGER |  | không |  |
| `locked_until` | DATETIME |  | có |  |
| `created_at` | DATETIME |  | không |  |

### `parent_students`

| Cột | Kiểu | Khóa chính | Cho phép rỗng | Khóa ngoại |
|---|---|---|---|---|
| `parent_id` | INTEGER | có | không | users.id |
| `student_id` | INTEGER | có | không | users.id |

### `classes`

| Cột | Kiểu | Khóa chính | Cho phép rỗng | Khóa ngoại |
|---|---|---|---|---|
| `id` | INTEGER | có | không |  |
| `code` | VARCHAR(32) |  | không |  |
| `name` | VARCHAR(120) |  | không |  |
| `schedule` | VARCHAR(200) |  | có |  |
| `teacher_id` | INTEGER |  | có | users.id |
| `created_at` | DATETIME |  | không |  |

### `enrollments`

| Cột | Kiểu | Khóa chính | Cho phép rỗng | Khóa ngoại |
|---|---|---|---|---|
| `id` | INTEGER | có | không |  |
| `class_id` | INTEGER |  | không | classes.id |
| `student_id` | INTEGER |  | không | users.id |
| `enrolled_at` | DATETIME |  | không |  |

### `attendance`

| Cột | Kiểu | Khóa chính | Cho phép rỗng | Khóa ngoại |
|---|---|---|---|---|
| `id` | INTEGER | có | không |  |
| `class_id` | INTEGER |  | không | classes.id |
| `student_id` | INTEGER |  | không | users.id |
| `date` | DATE |  | không |  |
| `status` | VARCHAR(16) |  | không |  |
| `note` | VARCHAR(300) |  | có |  |
| `recorded_by` | INTEGER |  | có | users.id |
| `recorded_at` | DATETIME |  | không |  |

### `scores`

| Cột | Kiểu | Khóa chính | Cho phép rỗng | Khóa ngoại |
|---|---|---|---|---|
| `id` | INTEGER | có | không |  |
| `class_id` | INTEGER |  | không | classes.id |
| `student_id` | INTEGER |  | không | users.id |
| `kind` | VARCHAR(40) |  | không |  |
| `value` | NUMERIC(5, 2) |  | không |  |
| `max_value` | NUMERIC(5, 2) |  | không |  |
| `note` | VARCHAR(300) |  | có |  |
| `recorded_by` | INTEGER |  | có | users.id |
| `recorded_at` | DATETIME |  | không |  |

### `tuition_records`

| Cột | Kiểu | Khóa chính | Cho phép rỗng | Khóa ngoại |
|---|---|---|---|---|
| `id` | INTEGER | có | không |  |
| `student_id` | INTEGER |  | không | users.id |
| `class_id` | INTEGER |  | có | classes.id |
| `amount` | NUMERIC(12, 2) |  | không |  |
| `base_amount` | NUMERIC(12, 2) |  | có |  |
| `discount_percent` | INTEGER |  | có |  |
| `promo_code` | VARCHAR(32) |  | có |  |
| `due_date` | DATE |  | không |  |
| `status` | VARCHAR(16) |  | không |  |
| `paid_at` | DATETIME |  | có |  |
| `note` | VARCHAR(300) |  | có |  |
| `created_at` | DATETIME |  | không |  |

### `payment_notices`

| Cột | Kiểu | Khóa chính | Cho phép rỗng | Khóa ngoại |
|---|---|---|---|---|
| `id` | INTEGER | có | không |  |
| `amount` | NUMERIC(12, 2) |  | không |  |
| `content` | VARCHAR(200) |  | không |  |
| `received_at` | DATETIME |  | không |  |
| `processed_at` | DATETIME |  | có |  |
| `result` | VARCHAR(32) |  | có |  |
| `tuition_id` | INTEGER |  | có | tuition_records.id |

### `email_outbox`

| Cột | Kiểu | Khóa chính | Cho phép rỗng | Khóa ngoại |
|---|---|---|---|---|
| `id` | INTEGER | có | không |  |
| `class_id` | INTEGER |  | không | classes.id |
| `teacher_id` | INTEGER |  | có | users.id |
| `to_email` | VARCHAR(254) |  | có |  |
| `session_date` | DATE |  | không |  |
| `subject` | VARCHAR(200) |  | không |  |
| `body` | TEXT |  | không |  |
| `status` | VARCHAR(16) |  | không |  |
| `error` | VARCHAR(300) |  | có |  |
| `created_at` | DATETIME |  | không |  |

### `course_prices`

| Cột | Kiểu | Khóa chính | Cho phép rỗng | Khóa ngoại |
|---|---|---|---|---|
| `class_id` | INTEGER | có | không | classes.id |
| `unit_price` | NUMERIC(12, 2) |  | không |  |
| `sessions` | INTEGER |  | không |  |
| `materials_fee` | NUMERIC(12, 2) |  | không |  |
| `updated_at` | DATETIME |  | không |  |

### `promo_codes`

| Cột | Kiểu | Khóa chính | Cho phép rỗng | Khóa ngoại |
|---|---|---|---|---|
| `id` | INTEGER | có | không |  |
| `code` | VARCHAR(32) |  | không |  |
| `percent` | INTEGER |  | không |  |
| `description` | VARCHAR(200) |  | có |  |
| `is_active` | BOOLEAN |  | không |  |
| `created_at` | DATETIME |  | không |  |

### `coach_sessions`

| Cột | Kiểu | Khóa chính | Cho phép rỗng | Khóa ngoại |
|---|---|---|---|---|
| `id` | INTEGER | có | không |  |
| `user_id` | INTEGER |  | không | users.id |
| `kind` | VARCHAR(16) |  | không |  |
| `input_text` | TEXT |  | không |  |
| `feedback` | TEXT |  | không |  |
| `provider` | VARCHAR(32) |  | không |  |
| `analysis` | JSON |  | có |  |
| `overall` | FLOAT |  | có |  |
| `created_at` | DATETIME |  | không |  |

### `ai_notes`

| Cột | Kiểu | Khóa chính | Cho phép rỗng | Khóa ngoại |
|---|---|---|---|---|
| `id` | INTEGER | có | không |  |
| `kind` | VARCHAR(16) |  | không |  |
| `class_id` | INTEGER |  | không | classes.id |
| `student_id` | INTEGER |  | không | users.id |
| `author_id` | INTEGER |  | có | users.id |
| `content` | TEXT |  | không |  |
| `provider` | VARCHAR(32) |  | không |  |
| `status` | VARCHAR(16) |  | không |  |
| `created_at` | DATETIME |  | không |  |
| `updated_at` | DATETIME |  | không |  |
| `published_at` | DATETIME |  | có |  |

Migration (6): `0001_initial_schema.py`, `0002_ai_notes.py`, `0003_coach_analysis.py`, `0004_tuition_pricing.py`, `0005_payment_notices.py`, `0006_teacher_digest.py`

## 4. Test

Lần chạy: `169 passed, 1 warning in 542.12s (0:09:02)` (ngày 2026-11-30).

| File test | Số test |
|---|---|
| `test_advice_rules.py` | 4 |
| `test_ai.py` | 18 |
| `test_api.py` | 24 |
| `test_classes_delete.py` | 5 |
| `test_coach.py` | 22 |
| `test_config.py` | 13 |
| `test_coverage.py` | 19 |
| `test_extra.py` | 19 |
| `test_gemini_failover.py` | 26 |
| `test_notifications.py` | 7 |
| `test_tuition_edit.py` | 12 |
| **Tổng** | **169** |

Độ phủ từng file (`backend/app/`):

| File | Độ phủ |
|---|---|
| `__init__.py` | 100.0% |
| `clock.py` | 80.0% |
| `config.py` | 100.0% |
| `crud/__init__.py` | 100.0% |
| `crud/ai_notes.py` | 98.0% |
| `crud/attendance.py` | 95.7% |
| `crud/classes.py` | 100.0% |
| `crud/coach.py` | 100.0% |
| `crud/common.py` | 100.0% |
| `crud/notifications.py` | 100.0% |
| `crud/scores.py` | 100.0% |
| `crud/tuition.py` | 95.0% |
| `crud/users.py` | 100.0% |
| `db.py` | 100.0% |
| `deps.py` | 100.0% |
| `error_handlers.py` | 93.8% |
| `errors.py` | 100.0% |
| `logging_config.py` | 100.0% |
| `main.py` | 87.5% |
| `models.py` | 100.0% |
| `pagination.py` | 100.0% |
| `params.py` | 100.0% |
| `routers/__init__.py` | 100.0% |
| `routers/ai.py` | 99.1% |
| `routers/attendance.py` | 100.0% |
| `routers/auth.py` | 100.0% |
| `routers/classes.py` | 98.0% |
| `routers/coach.py` | 100.0% |
| `routers/notifications.py` | 100.0% |
| `routers/reports.py` | 100.0% |
| `routers/scores.py` | 100.0% |
| `routers/tuition.py` | 96.8% |
| `routers/users.py` | 100.0% |
| `schemas.py` | 100.0% |
| `security.py` | 89.5% |
| `seed.py` | 96.3% |
| `services/__init__.py` | 100.0% |
| `services/advice_rules.py` | 100.0% |
| `services/coach.py` | 99.4% |
| `services/gemini.py` | 100.0% |
| `services/insights.py` | 100.0% |
| `services/insights_ai.py` | 98.7% |
| `services/pricing.py` | 100.0% |
| `services/report.py` | 95.7% |
| `services/scheduler.py` | 78.4% |
| `services/stats.py` | 100.0% |
| `services/teacher_digest.py` | 94.0% |
| `services/tuition_jobs.py` | 91.2% |
| `services/writing_task2.py` | 100.0% |
| **Tổng** | **98.07%** |

## 5. Giao diện

| Đường dẫn | Vai trò được vào | Trang |
|---|---|---|
| `/login` | công khai (chưa đăng nhập) | Login |
| `/` | mọi vai trò đã đăng nhập | Dashboard |
| `/account` | mọi vai trò đã đăng nhập | Account |
| `/classes` | admin, teacher | Classes |
| `/classes/:id` | admin, teacher | ClassDetail |
| `/users` | admin | Users |
| `/notifications` | admin, teacher | Notifications |
| `/attendance` | student, parent | Attendance |
| `/grades` | student, parent | Grades |
| `/tuition` | admin, student, parent | Tuition |
| `/coach` | admin, teacher, student | Coach |
| `* (mọi đường dẫn khác, trang 404)` | mọi vai trò đã đăng nhập | NotFound |

Trang (12): Account, Attendance, ClassDetail, Classes, Coach, Dashboard, Grades, Login, NotFound, Notifications, Tuition, Users

Thành phần (12): AiTabs, BankReconcile, ErrorBoundary, Hero, Layout, PriceSettings, StudentPicker, Tabs, ThemePicker, charts, feedback, ui

Ảnh màn hình (23): 01-login.png, 02-admin-dashboard.png, 03-admin-classes.png, 04-teacher-attendance.png, 05-teacher-report.png, 06-admin-tuition.png, 07-parent-attendance.png, 08-student-grades.png, 09-coach.png, 10-swagger.png, 11-admin-users.png, 12-student-dashboard.png, 13-teacher-risk.png, 14-teacher-reviews.png, 15-account.png, 16-parent-review.png, 17-not-found.png, 18-theme-picker.png, 19-confirm-delete-class.png, 20-toast-error.png, 21-admin-class-detail.png, 22-admin-tuition-edit.png, 23-confirm-delete-tuition.png

## 6. Phiên bản thư viện

Python (`backend/requirements.txt`):

| Thư viện | Phiên bản |
|---|---|
| fastapi | 0.115.6 |
| uvicorn[standard] | 0.34.0 |
| sqlalchemy | 2.0.36 |
| psycopg[binary] | 3.2.3 |
| alembic | 1.14.0 |
| pydantic | 2.10.3 |
| pydantic-settings | 2.7.0 |
| PyJWT | 2.10.1 |
| bcrypt | 4.2.1 |
| pandas | 2.2.3 |
| openpyxl | 3.1.5 |
| httpx | 0.28.1 |
| pytest | 8.3.4 |
| pytest-cov | 6.0.0 |
| python-multipart | 0.0.20 |

JavaScript (`frontend/package.json`, bản cài thật theo `package-lock.json`):

| Thư viện | Khai báo | Cài thật | Loại |
|---|---|---|---|
| @fontsource-variable/inter | ^5.3.0 | 5.3.0 | dependencies |
| @fontsource-variable/plus-jakarta-sans | ^5.3.0 | 5.3.0 | dependencies |
| lucide-react | ^1.58.0 | 1.58.0 | dependencies |
| react | ^19.2.0 | 19.3.0 | dependencies |
| react-dom | ^19.2.0 | 19.3.0 | dependencies |
| react-router-dom | ^7.13.0 | 7.18.4 | dependencies |
| @vitejs/plugin-react | ^5.1.1 | 5.2.0 | devDependencies |
| autoprefixer | ^10.4.23 | 10.6.1 | devDependencies |
| postcss | ^8.5.6 | 8.5.30 | devDependencies |
| tailwindcss | ^3.4.17 | 3.4.19 | devDependencies |
| vite | ^7.2.4 | 7.3.7 | devDependencies |

## 7. Dữ liệu máy đọc (dùng cho script kiểm tra)

```json
{
 "repo_url": "https://github.com/thaiphatcaifa/HKII-FastAPI",
 "api": {
  "paths": 50,
  "operations": 66,
  "by_tag": {
   "tuition": 16,
   "ai": 10,
   "classes": 9,
   "users": 9,
   "scores": 5,
   "auth": 4,
   "coach": 4,
   "attendance": 3,
   "reports": 3,
   "notifications": 2,
   "system": 1
  }
 },
 "db": {
  "tables": 13,
  "columns_total": 99,
  "columns": {
   "users": 10,
   "parent_students": 2,
   "classes": 6,
   "enrollments": 4,
   "attendance": 8,
   "scores": 9,
   "tuition_records": 12,
   "payment_notices": 7,
   "email_outbox": 10,
   "course_prices": 5,
   "promo_codes": 6,
   "coach_sessions": 9,
   "ai_notes": 11
  },
  "migrations": 6
 },
 "tests": {
  "collected": 169,
  "per_file": {
   "test_advice_rules.py": 4,
   "test_ai.py": 18,
   "test_api.py": 24,
   "test_classes_delete.py": 5,
   "test_coach.py": 22,
   "test_config.py": 13,
   "test_coverage.py": 19,
   "test_extra.py": 19,
   "test_gemini_failover.py": 26,
   "test_notifications.py": 7,
   "test_tuition_edit.py": 12
  },
  "passed": 169,
  "failed": 0,
  "run_line": "169 passed, 1 warning in 542.12s (0:09:02)",
  "coverage_percent": 98.07,
  "coverage_rounded": 98,
  "statements": 2797,
  "missing": 54,
  "coverage_files": {
   "__init__.py": 100.0,
   "clock.py": 80.0,
   "config.py": 100.0,
   "crud/__init__.py": 100.0,
   "crud/ai_notes.py": 98.0,
   "crud/attendance.py": 95.7,
   "crud/classes.py": 100.0,
   "crud/coach.py": 100.0,
   "crud/common.py": 100.0,
   "crud/notifications.py": 100.0,
   "crud/scores.py": 100.0,
   "crud/tuition.py": 95.0,
   "crud/users.py": 100.0,
   "db.py": 100.0,
   "deps.py": 100.0,
   "error_handlers.py": 93.8,
   "errors.py": 100.0,
   "logging_config.py": 100.0,
   "main.py": 87.5,
   "models.py": 100.0,
   "pagination.py": 100.0,
   "params.py": 100.0,
   "routers/__init__.py": 100.0,
   "routers/ai.py": 99.1,
   "routers/attendance.py": 100.0,
   "routers/auth.py": 100.0,
   "routers/classes.py": 98.0,
   "routers/coach.py": 100.0,
   "routers/notifications.py": 100.0,
   "routers/reports.py": 100.0,
   "routers/scores.py": 100.0,
   "routers/tuition.py": 96.8,
   "routers/users.py": 100.0,
   "schemas.py": 100.0,
   "security.py": 89.5,
   "seed.py": 96.3,
   "services/__init__.py": 100.0,
   "services/advice_rules.py": 100.0,
   "services/coach.py": 99.4,
   "services/gemini.py": 100.0,
   "services/insights.py": 100.0,
   "services/insights_ai.py": 98.7,
   "services/pricing.py": 100.0,
   "services/report.py": 95.7,
   "services/scheduler.py": 78.4,
   "services/stats.py": 100.0,
   "services/teacher_digest.py": 94.0,
   "services/tuition_jobs.py": 91.2,
   "services/writing_task2.py": 100.0
  },
  "run_date": "2026-11-30"
 },
 "frontend": {
  "route_count": 12,
  "page_count": 12,
  "component_count": 12,
  "screenshot_count": 23,
  "pages": [
   "Account",
   "Attendance",
   "ClassDetail",
   "Classes",
   "Coach",
   "Dashboard",
   "Grades",
   "Login",
   "NotFound",
   "Notifications",
   "Tuition",
   "Users"
  ],
  "components": [
   "AiTabs",
   "BankReconcile",
   "ErrorBoundary",
   "Hero",
   "Layout",
   "PriceSettings",
   "StudentPicker",
   "Tabs",
   "ThemePicker",
   "charts",
   "feedback",
   "ui"
  ],
  "screenshots": [
   "01-login.png",
   "02-admin-dashboard.png",
   "03-admin-classes.png",
   "04-teacher-attendance.png",
   "05-teacher-report.png",
   "06-admin-tuition.png",
   "07-parent-attendance.png",
   "08-student-grades.png",
   "09-coach.png",
   "10-swagger.png",
   "11-admin-users.png",
   "12-student-dashboard.png",
   "13-teacher-risk.png",
   "14-teacher-reviews.png",
   "15-account.png",
   "16-parent-review.png",
   "17-not-found.png",
   "18-theme-picker.png",
   "19-confirm-delete-class.png",
   "20-toast-error.png",
   "21-admin-class-detail.png",
   "22-admin-tuition-edit.png",
   "23-confirm-delete-tuition.png"
  ]
 },
 "python": {
  "fastapi": "0.115.6",
  "uvicorn[standard]": "0.34.0",
  "sqlalchemy": "2.0.36",
  "psycopg[binary]": "3.2.3",
  "alembic": "1.14.0",
  "pydantic": "2.10.3",
  "pydantic-settings": "2.7.0",
  "PyJWT": "2.10.1",
  "bcrypt": "4.2.1",
  "pandas": "2.2.3",
  "openpyxl": "3.1.5",
  "httpx": "0.28.1",
  "pytest": "8.3.4",
  "pytest-cov": "6.0.0",
  "python-multipart": "0.0.20"
 },
 "npm": {
  "@fontsource-variable/inter": "5.3.0",
  "@fontsource-variable/plus-jakarta-sans": "5.3.0",
  "lucide-react": "1.58.0",
  "react": "19.3.0",
  "react-dom": "19.3.0",
  "react-router-dom": "7.18.4",
  "@vitejs/plugin-react": "5.2.0",
  "autoprefixer": "10.6.1",
  "postcss": "8.5.30",
  "tailwindcss": "3.4.19",
  "vite": "7.3.7"
 }
}
```
