## Library Management System (MySQL)

### Structure
- `sql/00_create_database.sql`: Creates database and selects it
- `sql/01_schema.sql`: Core tables, relationships, and indexes
- `sql/03_procedures.sql`: Stored procedures for borrow/return workflows
- `sql/04_functions.sql`: Utility SQL functions (e.g., fine calculation)
- `sql/05_triggers.sql`: Triggers enforcing integrity and automation
- `sql/06_seed.sql`: Seed data for quick testing
- `sql/07_reports.sql`: Views and sample analytics queries
- `sql/08_tests.sql`: Exercises main flows end-to-end

### Prerequisites
- MySQL 8.0+
- Python 3.10+

### How to run (MySQL schema)
1. Open a terminal in the project root.
2. Launch MySQL client and login:
   ```bash
   mysql -u root -p
   ```
3. Inside the MySQL client, execute the scripts in order (adjust the path if needed):
   ```sql
   SOURCE sql/00_create_database.sql;
   SOURCE sql/01_schema.sql;
   SOURCE sql/04_functions.sql;
   SOURCE sql/03_procedures.sql;
   SOURCE sql/05_triggers.sql;
   SOURCE sql/06_seed.sql;
   SOURCE sql/07_reports.sql;
   SOURCE sql/08_tests.sql;
   ```

### Streamlit App (Dashboard + CRUD)
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. (Optional) Initialize the database from SQL scripts using Python:
   ```bash
   python -m app.init_db
   ```
3. Set environment variables (or use sidebar fields in the app):
   ```bash
   set DB_HOST=localhost
   set DB_PORT=3306
   set DB_USER=root
   set DB_PASSWORD=yourpassword
   set DB_NAME=library_mgmt
   ```
   On PowerShell, use:
   ```powershell
   $env:DB_HOST="localhost"
   $env:DB_PORT="3306"
   $env:DB_USER="root"
   $env:DB_PASSWORD="yourpassword"
   $env:DB_NAME="library_mgmt"
   ```
4. Run the app:
   ```bash
   streamlit run streamlit_app.py
   ```

The app provides:
- Dashboard KPIs + charts (popular books/authors)
- Books and Borrowers CRUD (simple create)
- Borrow/Return flows using stored procedures
- Search by title/author with availability

### Notes
- All scripts assume the active database is `library_mgmt` (created by `00_create_database.sql`).
- You can rerun tests by re-sourcing `sql/08_tests.sql`. To reset the environment, drop the database and run from the top.
