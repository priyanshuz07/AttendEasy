# AttendEasy

AttendEasy is a local Django attendance portal for teachers. It uses the `attendance_config` project and the `attendance` app.

## Set up and sign in

Use Python 3.11 or newer. Open a terminal in the `AttendEasy` folder. Create and activate the virtual environment on a new installation.

**macOS or Linux**

```sh
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the dependencies and initialize the local database.

```sh
python -m pip install -r requirements.txt
python manage.py migrate
```

Create a teacher account. Replace `teacher` with your preferred username and enter a password when prompted.

```sh
python manage.py createteacher teacher
python manage.py runserver 127.0.0.1:8003
```

Open [AttendEasy](http://127.0.0.1:8003/) and sign in with the account you created. The `createteacher` command assigns the account to the local `Teachers` group.

### Local demo login

For this local installation, use:

- **Username:** `teacher`
- **Password:** `AttendEasy@2026!`

The credentials can be reset or replaced with `python manage.py createteacher teacher` if needed.

## Use the portal

1. Open **Students** to add, edit, or delete students. Each roll number is unique within its class. Deleting a student also deletes their attendance history.
2. Open **Subjects** to add a subject. The initial migration data includes 10 fictional students and three subjects.
3. Open **Mark attendance**, choose a date and subject, and select **Load roster**. Mark each student **Present** or **Absent**, then select **Save attendance**. Loading the same sheet shows the saved marks. Saving changes updates those rows in place.
4. Open **Attendance records** to see the log and each student's attendance percentage. The date and subject filters apply to both tables. The rate is present marks divided by all recorded marks, multiplied by 100. A dash indicates that the student has zero recorded marks in the selected view.

## Local project files

Django creates `db.sqlite3` in the project folder. It stores the roster, subjects, attendance, teacher accounts, and Django sessions. AttendEasy generates `.secret_key` on first use and reuses that key on subsequent starts. Keep both files with this installation to preserve the data and sessions. The virtual environment and runtime files are excluded by `.gitignore`.

The `attendeasy_session` and `attendeasy_csrf` cookies use the default host-only scope. Dependencies, templates, and static assets live within this project. The development server is intended for the loopback address shown above.

## Verify

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

The tests use a separate temporary database. They cover teacher access and cookie isolation, percent calculations and filters, incomplete sheets, and duplicate prevention in both SQLite and repeated form saves.
