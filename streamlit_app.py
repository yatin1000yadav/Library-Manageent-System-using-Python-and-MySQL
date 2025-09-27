import os
import pandas as pd
import plotly.express as px
import streamlit as st
from app.db import fetch_df, execute_sql, call_procedure

st.set_page_config(page_title="Library Management", layout="wide")

# Sidebar: DB config
with st.sidebar:
	st.header("Database Settings")
	host = st.text_input("Host", os.getenv("DB_HOST", "localhost"))
	port = st.number_input("Port", value=int(os.getenv("DB_PORT", "3306")))
	user = st.text_input("User", os.getenv("DB_USER", "root"))
	password = st.text_input("Password", os.getenv("DB_PASSWORD", ""), type="password")
	dbname = st.text_input("Database", os.getenv("DB_NAME", "library_mgmt"))
	if st.button("Apply DB Settings"):
		os.environ["DB_HOST"] = host
		os.environ["DB_PORT"] = str(port)
		os.environ["DB_USER"] = user
		os.environ["DB_PASSWORD"] = password
		os.environ["DB_NAME"] = dbname
		st.experimental_rerun()

st.title("📚 Library Management System")

missing_creds = os.getenv("DB_USER", "") == "" or os.getenv("DB_HOST", "") == ""

if missing_creds:
	st.info("Set database settings in the sidebar and click 'Apply DB Settings'.")
	st.stop()

# Tabs
dashboard_tab, books_tab, borrowers_tab, loans_tab, search_tab = st.tabs([
		"Dashboard",
		"Books",
		"Borrowers",
		"Loans",
		"Search",
	])

with dashboard_tab:
	try:
		col1, col2, col3, col4 = st.columns(4)
		kpi_total_books = fetch_df("SELECT COUNT(*) AS c FROM book")
		kpi_total_copies = fetch_df("SELECT COUNT(*) AS c FROM book_copy")
		kpi_available = fetch_df("SELECT SUM(status='available') AS c FROM book_copy")
		kpi_active_loans = fetch_df("SELECT COUNT(*) AS c FROM loan WHERE status='active'")
		col1.metric("Books", int(kpi_total_books.iloc[0,0] if not kpi_total_books.empty else 0))
		col2.metric("Copies", int(kpi_total_copies.iloc[0,0] if not kpi_total_copies.empty else 0))
		col3.metric("Available", int(kpi_available.iloc[0,0] if not kpi_available.empty else 0))
		col4.metric("Active Loans", int(kpi_active_loans.iloc[0,0] if not kpi_active_loans.empty else 0))

		left, right = st.columns(2)
		with left:
			popular = fetch_df("SELECT * FROM v_popular_books LIMIT 20")
			fig = px.bar(popular, x="title", y="total_loans", title="Popular Books")
			st.plotly_chart(fig, use_container_width=True)
		with right:
			popular_auth = fetch_df("SELECT * FROM v_popular_authors LIMIT 20")
			fig2 = px.bar(popular_auth, x="full_name", y="total_loans", title="Popular Authors")
			st.plotly_chart(fig2, use_container_width=True)
	except Exception as e:
		st.error(f"Dashboard error: {e}")

with books_tab:
	st.subheader("Books")
	try:
		books = fetch_df("""
			SELECT b.book_id, b.title, b.isbn_13, p.name AS publisher, b.published_year,
				(SELECT GROUP_CONCAT(a.full_name SEPARATOR ', ')
				 FROM book_author ba JOIN author a ON a.author_id = ba.author_id
				 WHERE ba.book_id = b.book_id) AS authors
			FROM book b LEFT JOIN publisher p ON p.publisher_id = b.publisher_id
			ORDER BY b.title
		""")
		st.dataframe(books, use_container_width=True)
	except Exception as e:
		st.error(f"Load books error: {e}")
	with st.expander("Add Book"):
		title = st.text_input("Title")
		isbn = st.text_input("ISBN-13")
		published_year = st.number_input("Published Year", min_value=1800, max_value=2100, value=2020)
		if st.button("Create Book") and title:
			try:
				execute_sql(
					"INSERT INTO book(title, isbn_13, published_year) VALUES(%s,%s,%s)",
					(title, isbn if isbn else None, int(published_year)),
				)
				st.success("Book created")
				st.experimental_rerun()
			except Exception as e:
				st.error(str(e))

with borrowers_tab:
	st.subheader("Borrowers")
	try:
		borrowers = fetch_df("SELECT borrower_id, full_name, email, phone, active FROM borrower ORDER BY full_name")
		st.dataframe(borrowers, use_container_width=True)
	except Exception as e:
		st.error(f"Load borrowers error: {e}")
	with st.expander("Add Borrower"):
		first = st.text_input("First Name")
		last = st.text_input("Last Name")
		email = st.text_input("Email")
		phone = st.text_input("Phone")
		try:
			btype = fetch_df("SELECT borrower_type_id, name FROM borrower_type ORDER BY name")
			bt_map = {row["name"]: int(row["borrower_type_id"]) for _, row in btype.iterrows()} if not btype.empty else {}
		except Exception:
			bt_map = {}
		bt = st.selectbox("Type", list(bt_map.keys())) if bt_map else None
		if st.button("Create Borrower") and first and last and email and bt is not None:
			try:
				execute_sql(
					"INSERT INTO borrower(borrower_type_id, first_name, last_name, email, phone) VALUES(%s,%s,%s,%s,%s)",
					(bt_map[bt], first, last, email, phone or None),
				)
				st.success("Borrower created")
				st.experimental_rerun()
			except Exception as e:
				st.error(str(e))

with loans_tab:
	st.subheader("Borrow / Return")
	try:
		copies = fetch_df("SELECT copy_id, barcode, status FROM book_copy ORDER BY copy_id LIMIT 1000")
		borrowers = fetch_df("SELECT borrower_id, full_name FROM borrower WHERE active=1 ORDER BY full_name")
		col_a, col_b = st.columns(2)
		with col_a:
			copy_options = {f"{int(r['copy_id'])} - {r['barcode']} ({r['status']})": int(r['copy_id']) for _, r in copies.iterrows()} if not copies.empty else {}
			copy_choice = st.selectbox("Copy", list(copy_options.keys())) if copy_options else None
		with col_b:
			borrower_options = {f"{int(r['borrower_id'])} - {r['full_name']}": int(r['borrower_id']) for _, r in borrowers.iterrows()} if not borrowers.empty else {}
			borrower_choice = st.selectbox("Borrower", list(borrower_options.keys())) if borrower_options else None
		if st.button("Borrow Selected") and copy_choice and borrower_choice:
			try:
				call_procedure("sp_borrow_copy", [copy_options[copy_choice], borrower_options[borrower_choice]])
				st.success("Borrowed successfully")
				st.experimental_rerun()
			except Exception as e:
				st.error(str(e))

		st.divider()
		active = fetch_df("SELECT loan_id, copy_id, borrower_id, borrowed_at, due_at, status FROM loan WHERE status='active' ORDER BY borrowed_at DESC LIMIT 500")
		st.dataframe(active, use_container_width=True)
		loan_ids = [int(v) for v in list(active["loan_id"]) ] if not active.empty else []
		loan_id = st.selectbox("Active Loan", loan_ids) if loan_ids else None
		if st.button("Return Selected") and loan_id is not None:
			try:
				call_procedure("sp_return_copy", [loan_id])
				st.success("Returned successfully")
				st.experimental_rerun()
			except Exception as e:
				st.error(str(e))
	except Exception as e:
		st.error(f"Loans tab error: {e}")

with search_tab:
	st.subheader("Search Books")
	kw = st.text_input("Keyword")
	if st.button("Search") and kw:
		try:
			q = """
				SELECT DISTINCT b.book_id, b.title, b.isbn_13,
					(SELECT SUM(status='available') FROM book_copy c WHERE c.book_id=b.book_id) AS available_copies
				FROM book b
				JOIN book_author ba ON ba.book_id = b.book_id
				JOIN author a ON a.author_id = ba.author_id
				WHERE b.title LIKE %s OR a.full_name LIKE %s
				ORDER BY b.title
			"""
			res = fetch_df(q, (f"%{kw}%", f"%{kw}%"))
			st.dataframe(res, use_container_width=True)
		except Exception as e:
			st.error(f"Search error: {e}")
