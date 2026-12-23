# Fitness Kingdom | Gym Management System

## Windows quick start

Extract GMS.zip into a short writable directory such as C:\Projects\GMS. Use Python with pip on PATH. Tested on Windows with Python 3.15.3, Django 5.2.20 and SQLite. Internet is needed to install dependencies. No Node build is required.

Double-click Start-GMS.cmd. On first use, enter a manager username, optional email and a private password twice. Password typing is invisible. Open http://127.0.0.1:8000/ in Edge. Use Ctrl+C to stop. Run the same launcher to restart. There are no bundled credentials or preloaded members.

For manual installation, open PowerShell in the folder containing manage.py and run these commands. Run createmanager only to create a new manager. The ordinary Django createsuperuser command alone does not set the original gym role.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createmanager
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
~~~

If port 8000 is busy use 8001 in the final command and browser. If python is unavailable try py in the first command. Use manage.py changepassword followed by the username to reset a local account.

## Origin and changes

This is a modification of [SHZ-CODE's Fitness Kingdom](https://github.com/shz-code/fitness-kingdom-gym-ms/tree/de33a5acaac6a3adb4a56c1a8ca1ad15204080ac), MIT, copyright 2023 SHZ-CODE. See LICENCE and UPSTREAM.md. The original is a Django/MySQL staff application for gym billing, payroll, attendance, membership packages, equipment and private coaching. Its existing models, URL namespaces, staff roles, views and server-rendered forms made it a closer fit than the smaller Flask candidate with no setup guide.

The shared base and sidebar adapt the [Tabler 1.4.0 Bootstrap dashboard](https://github.com/tabler/tabler) vertical navigation, page wrapper, responsive cards, forms, tables and centered login layout. Navy and orange overrides live in static/gms.css. The original form markup retains local Tailwind utilities and jQuery handlers. Local Chart.js supplies the charts. Vendor licenses accompany the assets. Original screenshots under static/img belong to the upstream project. Current Edge captures are in screenshots and use fictional records created only in a temporary test database.

## Demonstration workflow

1. Sign in as manager. Create schedules for packages, coaches and staff. The upstream staff schedule choice is labelled Stuff. Add equipment categories in Django admin at /admin/equipment/equipmenttype/ and associate the same categories with equipment and plans.
2. Create a monthly or daily membership plan with a price in whole Bangladeshi taka. Add trainers and employees with their shifts. Use Members to register a member with a unique phone, plan and initial payment. Note the FKM identifier. Payments records receipts against bills. No online payment processor is involved.
3. Use Membership dates to review or renew access. New daily access lasts through the joining date and monthly access through the end of that calendar month. Older records with no expiry remain open. Access dates are separate from financial settlement. Change the date explicitly on renewal. Deactivate a member to stop recurring monthly charges. Prefer deactivation when history must be retained, since upstream deletions can cascade to related rows.
4. Under Attendance, click a member to display a signed QR badge. Scan with a keyboard-style QR reader into the scanner field or paste the text below the code. Submit once. Manual selection works without hardware. The badge identifies a record and staff verify the person. No webcam or identity verification service is included. Staff shift attendance remains on the employee dashboard.
5. Assign, revise and delete workout or diet instructions per member. BMI uses kg and cm, with no stored measurements. Profile & settings edits the signed-in account and links to password change.
6. Book equipment for one hour today or tomorrow within the allowed schedule. Trainer bookings last two hours. The original premium equipment category named Premium determines the 200 versus 400 taka session fee. Use Transactions to review receipts, expenses and pay staff.
7. Check Reports and Dashboard. Total members includes inactive records. Active requires an enabled account, assigned plan and no past expiry. Expired counts dates before today. Other covers the remainder. Trainers counts all coaches. Check-ins count unique member/day pairs, excluding staff shifts. Revenue sums incoming Debit amounts from month start through today, including private sessions. Funds are the separate upstream cash balance. Charts cover seven local dates and membership status. Empty data produces zero counts.

## Architecture and configuration

core/urls.py dispatches Django views. core/views.py retains authentication, shift logic and monthly billing. core/desk.py adds forms, check-ins, plan assignments and aggregate queries. core/validation.py checks common legacy submissions. member/migrations/0008 adds nullable Member.expires and the Visit and Program tables. Each member has many visits and programs. Visit has a database uniqueness constraint on member and day. No existing tables need to be dropped.

SQLite uses db.sqlite3 beside manage.py. Set GMS_DB to an absolute path to use a different SQLite file. The original Asia/Dhaka clock and currency are retained. Back up the database and .local-key together with the server stopped. The local key is automatically generated on first use. Changing it invalidates QR signatures. Keep both files private.

Optional MySQL uses the original backend. Install a compatible mysqlclient driver separately, create an empty database, and put USE_MYSQL=True, DB_NAME, DB_USER, DB_PASSWORD, DB_HOST and DB_PORT in core/.env as individual KEY=value lines. Run migrate. Switching databases does not transfer records. Back up legacy installations before migration. MySQL was not tested.

## Verification and scope

The Django tests in member/tests.py exercise manager and employee access, page rendering, registration, payment collection, monthly billing, expiry, duplicate and invalid check-ins, profile, BMI, programs, membership edits, deletions, salaries and bookings. Browser checks covered login, manager dashboard, attendance, members and mobile navigation. The QR image was generated and its payload tested without physical scanner hardware.

Use on localhost for coursework. Debug mode is enabled. Some legacy changes still use GET links, some original error handling is broad, and the original ledger uses floating-point amounts. Monthly processing runs on dashboard access and does not reconstruct all skipped months. Concurrent posting, every invalid form combination, all historical billing cases and every legacy role interaction have not been verified. Do not publicly deploy this development configuration.
