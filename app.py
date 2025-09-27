import os
import datetime as dt
import pandas as pd
import streamlit as st

from db import initialize_database, get_connection
from seed import seed_if_empty
from services.books import add_book, update_book, delete_book, list_books, search_books
from services.members import add_member, update_member, delete_member, list_members, search_members
from services.loans import issue_book, return_book, list_loans, active_loans_df
from reports import build_dashboard_metrics, build_charts
from utils import to_date_str


st.set_page_config(page_title="Library Management System", page_icon="📚", layout="wide")

# Ensure DB is ready and seed sample data on first run
initialize_database()
seed_if_empty()


def page_dashboard():
	st.title("📊 Dashboard")
	with get_connection() as conn:
		metrics = build_dashboard_metrics(conn)

	col1, col2, col3, col4 = st.columns(4)
	col1.metric("Total Books", metrics["total_books"])
	col2.metric("Total Members", metrics["total_members"])
	col3.metric("Active Loans", metrics["active_loans"])
	col4.metric("Overdue", metrics["overdue_loans"])

	charts = build_charts(metrics)
	c1, c2 = st.columns(2)
	with c1:
		st.subheader("Top Borrowed Books (All-Time)")
		st.altair_chart(charts["top_books"], use_container_width=True)
	with c2:
		st.subheader("Loans by Month")
		st.altair_chart(charts["loans_by_month"], use_container_width=True)


def page_books():
	st.title("📚 Books")

	with st.expander("Add Book", expanded=False):
		with st.form("add_book_form", clear_on_submit=True):
			c1, c2, c3 = st.columns(3)
			with c1:
				book_code = st.text_input("Book Code (unique)")
				name = st.text_input("Title")
				author = st.text_input("Author")
			with c2:
				category = st.text_input("Category")
				price = st.number_input("Price", min_value=0.0, value=0.0, step=0.5)
				total_copies = st.number_input("Total Copies", min_value=1, value=1, step=1)
			with c3:
				added_date = st.date_input("Added Date", value=dt.date.today())
				is_active = st.checkbox("Active", value=True)
			submitted = st.form_submit_button("Add Book")
			if submitted:
				ok, msg = add_book(
					book_code=book_code.strip(),
					name=name.strip(),
					author=author.strip(),
					category=category.strip(),
					price=float(price),
					added_date=to_date_str(added_date),
					total_copies=int(total_copies),
					is_active=1 if is_active else 0,
				)
				(st.success if ok else st.error)(msg)

	st.write("")
	q = st.text_input("Search by code/title/author/category")
	with st.spinner("Loading books..."):
		df = search_books(q) if q else list_books()
	st.dataframe(df, use_container_width=True)

	st.subheader("Edit/Delete Book")
	if not df.empty:
		selected = st.selectbox("Select a book", df["book_code"].tolist())
		row = df.loc[df["book_code"] == selected].iloc[0]
		with st.form("edit_book_form"):
			c1, c2, c3 = st.columns(3)
			with c1:
				name = st.text_input("Title", value=row["name"])
				author = st.text_input("Author", value=row["author"])
				category = st.text_input("Category", value=row["category"])
			with c2:
				price = st.number_input("Price", min_value=0.0, value=float(row["price"] or 0), step=0.5)
				total_copies = st.number_input("Total Copies", min_value=1, value=int(row["total_copies"] or 1), step=1)
				available_copies = st.number_input("Available Copies", min_value=0, value=int(row["available_copies"] or 0), step=1)
			with c3:
				is_active = st.checkbox("Active", value=bool(row["is_active"]))
			col_a, col_b = st.columns(2)
			update_clicked = col_a.form_submit_button("Update")
			delete_clicked = col_b.form_submit_button("Delete", type="secondary")

			if update_clicked:
				ok, msg = update_book(
					book_code=row["book_code"],
					name=name.strip(),
					author=author.strip(),
					category=category.strip(),
					price=float(price),
					total_copies=int(total_copies),
					available_copies=int(available_copies),
					is_active=1 if is_active else 0,
				)
				(st.success if ok else st.error)(msg)
				st.experimental_rerun()

			if delete_clicked:
				ok, msg = delete_book(row["book_code"])
				(st.success if ok else st.error)(msg)
				st.experimental_rerun()


def page_members():
	st.title("🧑 Members")

	with st.expander("Add Member", expanded=False):
		with st.form("add_member_form", clear_on_submit=True):
			c1, c2, c3 = st.columns(3)
			with c1:
				member_code = st.text_input("Member Code (unique)")
				name = st.text_input("Name")
			with c2:
				email = st.text_input("Email")
				phone = st.text_input("Phone")
			with c3:
				join_date = st.date_input("Join Date", value=dt.date.today())
				is_active = st.checkbox("Active", value=True)
			submitted = st.form_submit_button("Add Member")
			if submitted:
				ok, msg = add_member(
					member_code=member_code.strip(),
					name=name.strip(),
					email=email.strip(),
					phone=phone.strip(),
					join_date=to_date_str(join_date),
					is_active=1 if is_active else 0,
				)
				(st.success if ok else st.error)(msg)

	st.write("")
	q = st.text_input("Search by code/name/email/phone")
	with st.spinner("Loading members..."):
		df = search_members(q) if q else list_members()
	st.dataframe(df, use_container_width=True)

	st.subheader("Edit/Delete Member")
	if not df.empty:
		selected = st.selectbox("Select a member", df["member_code"].tolist())
		row = df.loc[df["member_code"] == selected].iloc[0]
		with st.form("edit_member_form"):
			c1, c2 = st.columns(2)
			with c1:
				name = st.text_input("Name", value=row["name"])
				email = st.text_input("Email", value=row["email"])
			with c2:
				phone = st.text_input("Phone", value=row["phone"])
				is_active = st.checkbox("Active", value=bool(row["is_active"]))
			col_a, col_b = st.columns(2)
			update_clicked = col_a.form_submit_button("Update")
			delete_clicked = col_b.form_submit_button("Delete", type="secondary")

			if update_clicked:
				ok, msg = update_member(
					member_code=row["member_code"],
					name=name.strip(),
					email=email.strip(),
					phone=phone.strip(),
					is_active=1 if is_active else 0,
				)
				(st.success if ok else st.error)(msg)
				st.experimental_rerun()

			if delete_clicked:
				ok, msg = delete_member(row["member_code"])
				(st.success if ok else st.error)(msg)
				st.experimental_rerun()


def page_loans():
	st.title("🔖 Loans")

	# Issue book
	with st.expander("Issue a Book", expanded=False):
		with st.form("issue_form"):
			books_df = list_books(active_only=True, available_only=True)
			members_df = list_members(active_only=True)
			b = st.selectbox("Book", books_df["book_code"].tolist() if not books_df.empty else [])
			m = st.selectbox("Member", members_df["member_code"].tolist() if not members_df.empty else [])
			issue_date = st.date_input("Issue Date", value=dt.date.today())
			due_days = st.number_input("Due in (days)", min_value=1, value=14, step=1)
			issue_clicked = st.form_submit_button("Issue")
			if issue_clicked:
				ok, msg = issue_book(
					book_code=b,
					member_code=m,
					issue_date=to_date_str(issue_date),
					due_in_days=int(due_days),
				)
				(st.success if ok else st.error)(msg)
				if ok:
					st.experimental_rerun()

	st.write("")
	st.subheader("Active Loans")
	with get_connection() as conn:
		df_active = active_loans_df(conn)
	st.dataframe(df_active, use_container_width=True)

	st.subheader("Return a Book")
	if not df_active.empty:
		selected = st.selectbox("Select active loan", df_active["loan_id"].tolist())
		return_date = st.date_input("Return Date", value=dt.date.today())
		returned = st.button("Mark as Returned")
		if returned:
			ok, msg = return_book(loan_id=int(selected), return_date=to_date_str(return_date))
			(st.success if ok else st.error)(msg)
			if ok:
				st.experimental_rerun()

	st.subheader("All Loans")
	df = list_loans()
	st.dataframe(df, use_container_width=True)


def page_reports():
	st.title("📈 Reports")
	with get_connection() as conn:
		metrics = build_dashboard_metrics(conn)
	charts = build_charts(metrics)

	st.altair_chart(charts["top_books"], use_container_width=True)
	st.altair_chart(charts["loans_by_month"], use_container_width=True)


def page_settings():
	st.title("⚙️ Settings")
	st.write("Database path:", os.path.abspath("library.db"))
	if st.button("Re-seed sample data"):
		seed_if_empty(force=True)
		st.success("Sample data re-seeded.")


PAGES = {
	"Dashboard": page_dashboard,
	"Books": page_books,
	"Members": page_members,
	"Loans": page_loans,
	"Reports": page_reports,
	"Settings": page_settings,
}


def main():
	st.sidebar.title("Library Management")
	choice = st.sidebar.radio("Navigate", list(PAGES.keys()), index=0)
	PAGES[choice]()


if __name__ == "__main__":
	main() 
