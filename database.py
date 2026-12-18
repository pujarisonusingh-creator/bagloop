"""SQLite database layer for BagLoop.

Tables: societies, buyers, pickups, inventory_batches, sales, sale_items,
expenses, activities, approved_plans.
"""

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "bagloop.db"


def _dict_row(cursor, row):
    return {col[0]: row[i] for i, col in enumerate(cursor.description)}


@contextmanager
def get_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = _dict_row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS societies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            flats INTEGER NOT NULL DEFAULT 0,
            bags_waiting INTEGER NOT NULL DEFAULT 0,
            contact TEXT DEFAULT '',
            area TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            is_demo INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS buyers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            wants TEXT DEFAULT '',
            price_per_bag REAL NOT NULL DEFAULT 0,
            contact TEXT DEFAULT '',
            location TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            is_demo INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS pickups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            society_id INTEGER NOT NULL REFERENCES societies(id),
            pickup_date TEXT NOT NULL,
            bags_collected INTEGER NOT NULL DEFAULT 0,
            bags_reusable INTEGER NOT NULL DEFAULT 0,
            bags_rejected INTEGER NOT NULL DEFAULT 0,
            rejection_reason TEXT DEFAULT '',
            transport_cost REAL NOT NULL DEFAULT 0,
            sorting_cost REAL NOT NULL DEFAULT 0,
            notes TEXT DEFAULT '',
            is_demo INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS inventory_batches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pickup_id INTEGER REFERENCES pickups(id),
            bag_type TEXT NOT NULL DEFAULT 'mixed',
            bag_size TEXT NOT NULL DEFAULT 'medium',
            quality TEXT NOT NULL DEFAULT 'good',
            quantity INTEGER NOT NULL DEFAULT 0,
            available INTEGER NOT NULL DEFAULT 0,
            reserved INTEGER NOT NULL DEFAULT 0,
            sold INTEGER NOT NULL DEFAULT 0,
            is_demo INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            buyer_id INTEGER NOT NULL REFERENCES buyers(id),
            sale_date TEXT NOT NULL,
            total_bags INTEGER NOT NULL DEFAULT 0,
            total_amount REAL NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'completed',
            payment_status TEXT NOT NULL DEFAULT 'pending',
            notes TEXT DEFAULT '',
            is_demo INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL REFERENCES sales(id),
            batch_id INTEGER NOT NULL REFERENCES inventory_batches(id),
            quantity INTEGER NOT NULL DEFAULT 0,
            price_per_bag REAL NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            description TEXT DEFAULT '',
            expense_date TEXT NOT NULL,
            pickup_id INTEGER REFERENCES pickups(id),
            is_demo INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT NOT NULL,
            description TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS approved_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_json TEXT NOT NULL,
            approved_by TEXT NOT NULL DEFAULT 'operator',
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        """)


def seed_demo_data():
    """Insert demo societies, buyers, pickups, sales. Safe to call twice."""
    with get_db() as db:
        existing = db.execute("SELECT COUNT(*) as c FROM societies WHERE is_demo=1").fetchone()["c"]
        if existing > 0:
            return False

        # Societies
        db.executemany(
            "INSERT INTO societies (name, flats, bags_waiting, area, notes, is_demo) VALUES (?,?,?,?,?,1)",
            [
                ("Sunrise Residency", 180, 420, "Madhapur", "Best yield, Sunday pickups recommended"),
                ("Green Valley Apartments", 240, 510, "Gachibowli", "High volume but low yield due to food stains"),
                ("Lake View Enclave", 120, 260, "Kondapur", "Mostly medium bags with intact handles"),
                ("Mehdipatnam Heights", 90, 150, "Mehdipatnam", "Small but clean, 40 min travel each way"),
            ],
        )

        # Buyers
        db.executemany(
            "INSERT INTO buyers (name, wants, price_per_bag, location, notes, is_demo) VALUES (?,?,?,?,?,1)",
            [
                ("Sharma Bakery", "small and medium bags", 3.0, "Kukatpally", "Refuses printed bags"),
                ("Krishna Boutique", "medium bags with handles", 4.0, "Jubilee Hills", "Medium only, pays best"),
                ("Lakshmi Vegetables", "any size", 2.0, "Ameerpet", "Accepts everything, pays least"),
                ("New Modern Kirana", "large bags", 3.0, "SR Nagar", "Slow payer (9-11 days)"),
            ],
        )

        # Pickups from seed data records
        pickups_data = [
            (1, "2026-10-13", 300, 250, 50, "Minor wear", 600, 700),
            (1, "2026-10-20", 410, 340, 70, "Light marks", 600, 700),
            (1, "2026-10-27", 240, 200, 40, "Minor wear", 600, 700),
            (1, "2026-11-17", 430, 355, 75, "Light marks", 600, 700),
            (2, "2026-10-12", 480, 140, 340, "Oil-stained from food delivery", 600, 700),
            (2, "2026-10-26", 505, 160, 345, "Wet and stained", 600, 700),
            (2, "2026-11-09", 520, 145, 375, "Food grease, 3hr sort time", 600, 700),
            (3, "2026-10-19", 240, 150, 90, "Torn handles", 600, 700),
            (3, "2026-11-16", 255, 160, 95, "Creased", 600, 700),
            (4, "2026-11-02", 140, 95, 45, "Dirt marks", 600, 700),
        ]
        db.executemany(
            "INSERT INTO pickups (society_id, pickup_date, bags_collected, bags_reusable, bags_rejected, rejection_reason, transport_cost, sorting_cost, is_demo) VALUES (?,?,?,?,?,?,?,?,1)",
            pickups_data,
        )

        # Inventory batches (from reusable bags)
        batches = [
            (1, "plain", "medium", "good", 250, 0, 0, 250),
            (2, "plain", "mixed", "good", 340, 0, 0, 340),
            (3, "plain", "medium", "good", 200, 0, 0, 200),
            (4, "plain", "mixed", "good", 355, 25, 0, 330),
            (5, "mixed", "mixed", "fair", 140, 0, 0, 140),
            (6, "mixed", "mixed", "fair", 160, 0, 0, 160),
            (7, "mixed", "mixed", "fair", 145, 0, 0, 145),
            (8, "plain", "medium", "good", 150, 50, 0, 100),
            (9, "plain", "medium", "good", 160, 60, 0, 100),
            (10, "plain", "small", "good", 95, 95, 0, 0),
        ]
        db.executemany(
            "INSERT INTO inventory_batches (pickup_id, bag_type, bag_size, quality, quantity, available, reserved, sold, is_demo) VALUES (?,?,?,?,?,?,?,?,1)",
            batches,
        )

        # Sales
        sales_data = [
            (1, "2026-10-14", 50, 150.0, "completed", "paid"),
            (1, "2026-11-11", 140, 420.0, "completed", "paid"),
            (2, "2026-10-15", 60, 240.0, "completed", "paid"),
            (2, "2026-10-29", 80, 320.0, "completed", "paid"),
            (2, "2026-11-18", 50, 200.0, "completed", "paid"),
            (3, "2026-10-16", 200, 400.0, "completed", "paid"),
            (3, "2026-10-30", 180, 360.0, "completed", "paid"),
            (4, "2026-10-17", 90, 270.0, "completed", "paid"),
            (4, "2026-11-19", 70, 210.0, "completed", "paid"),
        ]
        db.executemany(
            "INSERT INTO sales (buyer_id, sale_date, total_bags, total_amount, status, payment_status, is_demo) VALUES (?,?,?,?,?,?,1)",
            sales_data,
        )

        # Expenses
        expenses_data = [
            ("transport", 600, "Pickup transport - Sunrise Oct 13", "2026-10-13", 1),
            ("sorting", 700, "Sorting labour - Sunrise Oct 13", "2026-10-13", 1),
            ("transport", 600, "Pickup transport - Green Valley Oct 12", "2026-10-12", 5),
            ("sorting", 700, "Sorting labour - Green Valley Oct 12", "2026-10-12", 5),
            ("transport", 600, "Pickup transport - Lake View Oct 19", "2026-10-19", 8),
            ("sorting", 700, "Sorting labour - Lake View Oct 19", "2026-10-19", 8),
        ]
        db.executemany(
            "INSERT INTO expenses (category, amount, description, expense_date, pickup_id, is_demo) VALUES (?,?,?,?,?,1)",
            expenses_data,
        )

        # Activities
        db.executemany(
            "INSERT INTO activities (type, description, created_at) VALUES (?,?,?)",
            [
                ("pickup", "Collected 430 bags from Sunrise Residency (Sunday)", "2026-11-17 10:30:00"),
                ("sale", "Sold 140 plain bags to Sharma Bakery at Rs 3 each", "2026-11-11 14:00:00"),
                ("sale", "Sold 50 medium bags to Krishna Boutique at Rs 4 each", "2026-11-18 11:00:00"),
                ("pickup", "Collected 520 bags from Green Valley (145 reusable)", "2026-11-09 09:00:00"),
                ("sale", "Sold 70 large bags to New Modern Kirana at Rs 3 each", "2026-11-19 16:00:00"),
            ],
        )

    return True


# --- Query helpers ---

def get_dashboard_stats():
    with get_db() as db:
        p = db.execute("SELECT COALESCE(SUM(bags_collected),0) as collected, COALESCE(SUM(bags_reusable),0) as reusable, COALESCE(SUM(bags_rejected),0) as rejected FROM pickups").fetchone()
        s = db.execute("SELECT COALESCE(SUM(total_bags),0) as sold, COALESCE(SUM(total_amount),0) as revenue FROM sales").fetchone()
        e = db.execute("SELECT COALESCE(SUM(amount),0) as expenses FROM expenses").fetchone()
        yield_rate = round(p["reusable"] / p["collected"] * 100, 1) if p["collected"] > 0 else 0
        return {
            "collected": p["collected"],
            "reusable": p["reusable"],
            "rejected": p["rejected"],
            "sold": s["sold"],
            "revenue": s["revenue"],
            "expenses": e["expenses"],
            "profit": s["revenue"] - e["expenses"],
            "yield_rate": yield_rate,
        }


def get_societies():
    with get_db() as db:
        rows = db.execute("""
            SELECT s.*,
                COALESCE(SUM(p.bags_collected), 0) as total_collected,
                COALESCE(SUM(p.bags_reusable), 0) as total_reusable,
                COUNT(p.id) as pickup_count
            FROM societies s
            LEFT JOIN pickups p ON p.society_id = s.id
            GROUP BY s.id
            ORDER BY s.name
        """).fetchall()
        for r in rows:
            r["yield_rate"] = round(r["total_reusable"] / r["total_collected"] * 100, 1) if r["total_collected"] > 0 else 0
        return rows


def add_society(name, flats, bags_waiting, area="", contact="", notes=""):
    with get_db() as db:
        db.execute(
            "INSERT INTO societies (name, flats, bags_waiting, area, contact, notes) VALUES (?,?,?,?,?,?)",
            (name, flats, bags_waiting, area, contact, notes),
        )
        log_activity("society", f"Added society: {name}")
        return db.execute("SELECT last_insert_rowid() as id").fetchone()["id"]


def update_society(sid, **fields):
    allowed = {"name", "flats", "bags_waiting", "area", "contact", "notes"}
    sets = {k: v for k, v in fields.items() if k in allowed}
    if not sets:
        return
    clause = ", ".join(f"{k}=?" for k in sets)
    with get_db() as db:
        db.execute(f"UPDATE societies SET {clause} WHERE id=?", [*sets.values(), sid])


def delete_society(sid):
    with get_db() as db:
        name = db.execute("SELECT name FROM societies WHERE id=?", (sid,)).fetchone()
        db.execute("DELETE FROM societies WHERE id=?", (sid,))
        if name:
            log_activity("society", f"Removed society: {name['name']}")


def get_buyers():
    with get_db() as db:
        return db.execute("""
            SELECT b.*,
                COALESCE(SUM(s.total_bags), 0) as total_bought,
                COALESCE(SUM(s.total_amount), 0) as total_spent,
                COUNT(s.id) as sale_count
            FROM buyers b
            LEFT JOIN sales s ON s.buyer_id = b.id
            GROUP BY b.id
            ORDER BY b.name
        """).fetchall()


def add_buyer(name, wants, price_per_bag, location="", contact="", notes=""):
    with get_db() as db:
        db.execute(
            "INSERT INTO buyers (name, wants, price_per_bag, location, contact, notes) VALUES (?,?,?,?,?,?)",
            (name, wants, price_per_bag, location, contact, notes),
        )
        log_activity("buyer", f"Added buyer: {name}")
        return db.execute("SELECT last_insert_rowid() as id").fetchone()["id"]


def update_buyer(bid, **fields):
    allowed = {"name", "wants", "price_per_bag", "location", "contact", "notes"}
    sets = {k: v for k, v in fields.items() if k in allowed}
    if not sets:
        return
    clause = ", ".join(f"{k}=?" for k in sets)
    with get_db() as db:
        db.execute(f"UPDATE buyers SET {clause} WHERE id=?", [*sets.values(), bid])


def delete_buyer(bid):
    with get_db() as db:
        name = db.execute("SELECT name FROM buyers WHERE id=?", (bid,)).fetchone()
        db.execute("DELETE FROM buyers WHERE id=?", (bid,))
        if name:
            log_activity("buyer", f"Removed buyer: {name['name']}")


def get_pickups(society_id=None):
    with get_db() as db:
        if society_id:
            return db.execute("""
                SELECT p.*, s.name as society_name
                FROM pickups p JOIN societies s ON s.id = p.society_id
                WHERE p.society_id=? ORDER BY p.pickup_date DESC
            """, (society_id,)).fetchall()
        return db.execute("""
            SELECT p.*, s.name as society_name
            FROM pickups p JOIN societies s ON s.id = p.society_id
            ORDER BY p.pickup_date DESC
        """).fetchall()


def add_pickup(society_id, pickup_date, bags_collected, bags_reusable, bags_rejected, rejection_reason="", transport_cost=600, sorting_cost=700, notes="", bag_type="plain", bag_size="mixed", quality="good"):
    with get_db() as db:
        db.execute(
            "INSERT INTO pickups (society_id, pickup_date, bags_collected, bags_reusable, bags_rejected, rejection_reason, transport_cost, sorting_cost, notes) VALUES (?,?,?,?,?,?,?,?,?)",
            (society_id, pickup_date, bags_collected, bags_reusable, bags_rejected, rejection_reason, transport_cost, sorting_cost, notes),
        )
        pid = db.execute("SELECT last_insert_rowid() as id").fetchone()["id"]
        sname = db.execute("SELECT name FROM societies WHERE id=?", (society_id,)).fetchone()
        sn = sname["name"] if sname else "Unknown"

        if bags_reusable > 0:
            db.execute(
                "INSERT INTO inventory_batches (pickup_id, bag_type, bag_size, quality, quantity, available) VALUES (?,?,?,?,?,?)",
                (pid, bag_type, bag_size, quality, bags_reusable, bags_reusable),
            )

        if transport_cost > 0:
            db.execute(
                "INSERT INTO expenses (category, amount, description, expense_date, pickup_id) VALUES (?,?,?,?,?)",
                ("transport", transport_cost, f"Pickup transport - {sn} {pickup_date}", pickup_date, pid),
            )
        if sorting_cost > 0:
            db.execute(
                "INSERT INTO expenses (category, amount, description, expense_date, pickup_id) VALUES (?,?,?,?,?)",
                ("sorting", sorting_cost, f"Sorting labour - {sn} {pickup_date}", pickup_date, pid),
            )

        yield_pct = round(bags_reusable / bags_collected * 100) if bags_collected > 0 else 0
        log_activity("pickup", f"Collected {bags_collected} bags from {sn} ({bags_reusable} reusable, {yield_pct}% yield)")
        return pid


def get_inventory():
    with get_db() as db:
        return db.execute("""
            SELECT ib.*, s.name as society_name, p.pickup_date
            FROM inventory_batches ib
            JOIN pickups p ON p.id = ib.pickup_id
            JOIN societies s ON s.id = p.society_id
            ORDER BY ib.created_at DESC
        """).fetchall()


def get_inventory_stats():
    with get_db() as db:
        return db.execute("""
            SELECT
                COALESCE(SUM(available), 0) as available,
                COALESCE(SUM(reserved), 0) as reserved,
                COALESCE(SUM(sold), 0) as sold,
                COALESCE(SUM(CASE WHEN quality='unsuitable' THEN quantity ELSE 0 END), 0) as unsuitable
            FROM inventory_batches
        """).fetchone()


def get_sales():
    with get_db() as db:
        return db.execute("""
            SELECT s.*, b.name as buyer_name
            FROM sales s JOIN buyers b ON b.id = s.buyer_id
            ORDER BY s.sale_date DESC
        """).fetchall()


def get_available_batches():
    with get_db() as db:
        return db.execute("""
            SELECT ib.id, ib.bag_type, ib.bag_size, ib.quality, ib.available,
                   s.name as society_name, p.pickup_date
            FROM inventory_batches ib
            JOIN pickups p ON p.id = ib.pickup_id
            JOIN societies s ON s.id = p.society_id
            WHERE ib.available > 0 AND ib.quality != 'unsuitable'
            ORDER BY ib.created_at
        """).fetchall()


def add_sale(buyer_id, sale_date, total_bags, total_amount, notes="", payment_status="pending", batch_items=None):
    with get_db() as db:
        db.execute(
            "INSERT INTO sales (buyer_id, sale_date, total_bags, total_amount, payment_status, notes) VALUES (?,?,?,?,?,?)",
            (buyer_id, sale_date, total_bags, total_amount, payment_status, notes),
        )
        sid = db.execute("SELECT last_insert_rowid() as id").fetchone()["id"]

        if batch_items:
            for item in batch_items:
                bid = item["batch_id"]
                qty = item["quantity"]
                ppb = item.get("price_per_bag", 0)
                batch = db.execute("SELECT available FROM inventory_batches WHERE id=?", (bid,)).fetchone()
                if not batch or batch["available"] < qty:
                    raise ValueError(f"Batch {bid} has only {batch['available'] if batch else 0} available, cannot sell {qty}")
                db.execute("UPDATE inventory_batches SET available = available - ?, sold = sold + ? WHERE id=?", (qty, qty, bid))
                db.execute("INSERT INTO sale_items (sale_id, batch_id, quantity, price_per_bag) VALUES (?,?,?,?)", (sid, bid, qty, ppb))

        bname = db.execute("SELECT name FROM buyers WHERE id=?", (buyer_id,)).fetchone()
        if bname:
            log_activity("sale", f"Sold {total_bags} bags to {bname['name']} for Rs {total_amount}")
        return sid


def update_payment_status(sale_id, status):
    with get_db() as db:
        db.execute("UPDATE sales SET payment_status=? WHERE id=?", (status, sale_id))
        log_activity("sale", f"Payment status for sale #{sale_id} updated to {status}")


def get_expenses():
    with get_db() as db:
        return db.execute("SELECT * FROM expenses ORDER BY expense_date DESC").fetchall()


def add_expense(category, amount, description, expense_date, pickup_id=None):
    with get_db() as db:
        db.execute(
            "INSERT INTO expenses (category, amount, description, expense_date, pickup_id) VALUES (?,?,?,?,?)",
            (category, amount, description, expense_date, pickup_id),
        )
        log_activity("expense", f"{category}: Rs {amount} - {description}")


def get_activities(limit=20):
    with get_db() as db:
        return db.execute("SELECT * FROM activities ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()


def log_activity(atype, description):
    with get_db() as db:
        db.execute("INSERT INTO activities (type, description) VALUES (?,?)", (atype, description))


def delete_demo_data():
    with get_db() as db:
        db.execute("DELETE FROM sale_items WHERE sale_id IN (SELECT id FROM sales WHERE is_demo=1)")
        db.execute("DELETE FROM sales WHERE is_demo=1")
        db.execute("DELETE FROM inventory_batches WHERE is_demo=1")
        db.execute("DELETE FROM expenses WHERE is_demo=1")
        db.execute("DELETE FROM pickups WHERE is_demo=1")
        db.execute("DELETE FROM buyers WHERE is_demo=1")
        db.execute("DELETE FROM societies WHERE is_demo=1")
        db.execute("DELETE FROM activities")
        log_activity("system", "Demo data cleared")
    return True


def get_weekly_chart_data():
    with get_db() as db:
        rows = db.execute("""
            SELECT
                strftime('%Y-W%W', pickup_date) as week,
                SUM(bags_collected) as collected,
                SUM(bags_reusable) as reusable
            FROM pickups
            GROUP BY week
            ORDER BY week
            LIMIT 10
        """).fetchall()
        return rows


def get_best_society():
    with get_db() as db:
        row = db.execute("""
            SELECT s.name,
                COALESCE(SUM(p.bags_reusable), 0) as total_reusable,
                COALESCE(SUM(p.bags_collected), 0) as total_collected,
                CASE WHEN SUM(p.bags_collected) > 0
                    THEN ROUND(SUM(p.bags_reusable)*100.0/SUM(p.bags_collected), 1)
                    ELSE 0 END as yield_rate
            FROM societies s
            LEFT JOIN pickups p ON p.society_id = s.id
            GROUP BY s.id
            HAVING total_collected > 0
            ORDER BY yield_rate DESC, total_reusable DESC
            LIMIT 1
        """).fetchone()
        return row


def get_best_buyer():
    with get_db() as db:
        row = db.execute("""
            SELECT b.name,
                COALESCE(SUM(s.total_bags), 0) as total_bought,
                COALESCE(SUM(s.total_amount), 0) as total_spent,
                b.price_per_bag
            FROM buyers b
            LEFT JOIN sales s ON s.buyer_id = b.id
            GROUP BY b.id
            HAVING total_spent > 0
            ORDER BY total_spent DESC
            LIMIT 1
        """).fetchone()
        return row


def get_expense_breakdown():
    with get_db() as db:
        return db.execute("""
            SELECT category, COALESCE(SUM(amount), 0) as total,
                COUNT(*) as count
            FROM expenses
            GROUP BY category
            ORDER BY total DESC
        """).fetchall()


def get_revenue_by_buyer():
    with get_db() as db:
        return db.execute("""
            SELECT b.name, COALESCE(SUM(s.total_bags), 0) as bags,
                COALESCE(SUM(s.total_amount), 0) as revenue,
                COALESCE(SUM(CASE WHEN s.payment_status='paid' THEN s.total_amount ELSE 0 END), 0) as paid,
                COALESCE(SUM(CASE WHEN s.payment_status='pending' THEN s.total_amount ELSE 0 END), 0) as pending
            FROM buyers b
            LEFT JOIN sales s ON s.buyer_id = b.id
            GROUP BY b.id
            HAVING revenue > 0
            ORDER BY revenue DESC
        """).fetchall()


def approve_plan(plan_json, notes=""):
    with get_db() as db:
        db.execute(
            "INSERT INTO approved_plans (plan_json, notes) VALUES (?,?)",
            (plan_json, notes),
        )
        pid = db.execute("SELECT last_insert_rowid() as id").fetchone()["id"]
        db.execute("INSERT INTO activities (type, description) VALUES (?,?)", ("plan", f"Plan #{pid} approved by operator"))
        return pid


def get_approved_plans(limit=10):
    with get_db() as db:
        return db.execute(
            "SELECT * FROM approved_plans ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
