import sqlite3
from src.database import connect_db


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def assert_rejected(conn, sql, params=()):
    """Verify that the database rejects invalid data."""
    try:
        conn.execute(sql, params)
    except sqlite3.IntegrityError:
        return

    raise AssertionError(
        f"Database accepted invalid data:\n{sql}"
    )


def create_test_records(conn):
    """
    Create a basic set of temporary records used by
    multiple tests.
    """

    conn.execute("""
        INSERT INTO Users (Username, Email, Created_At)
        VALUES (?, ?, ?)
    """, ("test_user", "test@example.com", "2026-12-19T12:00:00Z"))

    user_id = conn.execute("""
        SELECT User_ID FROM Users WHERE Username = ?
    """, ("test_user",)).fetchone()["User_ID"]

    conn.execute("""
        INSERT INTO Countries (Country_Name)
        VALUES (?)
    """, ("Test Country",))

    country_id = conn.execute("""
        SELECT Country_ID FROM Countries
        WHERE Country_Name = ?
    """, ("Test Country",)).fetchone()["Country_ID"]

    conn.execute("""
        INSERT INTO Regions (
            Region_Name, Country_ID, Region_Type
        )
        VALUES (?, ?, ?)
    """, ("Test Region", country_id, "Region"))

    region_id = conn.execute("""
        SELECT Region_ID FROM Regions
        WHERE Region_Name = ?
    """, ("Test Region",)).fetchone()["Region_ID"]

    conn.execute("""
        INSERT INTO Producers (Producer_Name, Region_ID)
        VALUES (?, ?)
    """, ("Test Producer", region_id))

    producer_id = conn.execute("""
        SELECT Producer_ID FROM Producers
        WHERE Producer_Name = ?
    """, ("Test Producer",)).fetchone()["Producer_ID"]

    conn.execute("""
        INSERT INTO Wines (
            Wine_Name, Vintage, Producer_ID, Created_At
        )
        VALUES (?, NULL, ?, ?)
    """, ("Test NV Wine", producer_id, "2026-12-19T12:00:00Z"))

    wine_id = conn.execute("""
        SELECT Wine_ID FROM Wines
        WHERE Wine_Name = ?
    """, ("Test NV Wine",)).fetchone()["Wine_ID"]

    conn.execute("""
        INSERT INTO Grapes (Grape_Name, Color)
        VALUES (?, ?)
    """, ("Test Grape", "Red"))

    grape_id = conn.execute("""
        SELECT Grape_ID FROM Grapes
        WHERE Grape_Name = ?
    """, ("Test Grape",)).fetchone()["Grape_ID"]

    return {
        "user_id": user_id,
        "country_id": country_id,
        "region_id": region_id,
        "producer_id": producer_id,
        "wine_id": wine_id,
        "grape_id": grape_id
    }


# --------------------------------------------------
# TEST 1: TABLE STRUCTURE
# --------------------------------------------------

def test_tables_exist(conn):
    expected_tables = {
        "Users", "Countries", "Regions", "Producers",
        "Wines", "Grapes", "Wine_Grapes",
        "Tastings", "Purchases", "Wishlist"
    }

    cursor = conn.execute("""
        SELECT name FROM sqlite_master
        WHERE type = 'table'
        AND name NOT LIKE 'sqlite_%'
    """)

    actual_tables = {row["name"] for row in cursor.fetchall()}

    assert actual_tables == expected_tables, (
        f"Table mismatch. Missing: {expected_tables - actual_tables}; "
        f"Unexpected: {actual_tables - expected_tables}"
    )


# --------------------------------------------------
# TEST 2: PRIMARY KEYS
# --------------------------------------------------

def test_primary_keys(conn):
    expected_primary_keys = {
        "Users": ("User_ID",),
        "Countries": ("Country_ID",),
        "Regions": ("Region_ID",),
        "Producers": ("Producer_ID",),
        "Wines": ("Wine_ID",),
        "Grapes": ("Grape_ID",),
        "Wine_Grapes": ("Wine_ID", "Grape_ID"),
        "Tastings": ("Tasting_ID",),
        "Purchases": ("Purchase_ID",),
        "Wishlist": ("Wishlist_ID",)
    }

    for table, expected in expected_primary_keys.items():
        columns = conn.execute(
            f"PRAGMA table_info({table})"
        ).fetchall()

        actual = tuple(
            column["name"]
            for column in sorted(
                [c for c in columns if c["pk"] > 0],
                key=lambda c: c["pk"]
            )
        )

        assert actual == expected, (
            f"{table}: expected PK {expected}, got {actual}"
        )


# --------------------------------------------------
# TEST 3: FOREIGN KEYS
# --------------------------------------------------

def test_foreign_keys(conn):
    expected_foreign_keys = {
        "Regions": {
            ("Country_ID", "Countries", "Country_ID"),
            ("Parent_Region_ID", "Regions", "Region_ID"),
            ("Country_ID", "Regions", "Country_ID")
        },
        "Producers": {
            ("Region_ID", "Regions", "Region_ID")
        },
        "Wines": {
            ("Producer_ID", "Producers", "Producer_ID"),
            ("Region_ID", "Regions", "Region_ID")
        },
        "Wine_Grapes": {
            ("Wine_ID", "Wines", "Wine_ID"),
            ("Grape_ID", "Grapes", "Grape_ID")
        },
        "Tastings": {
            ("Wine_ID", "Wines", "Wine_ID"),
            ("User_ID", "Users", "User_ID")
        },
        "Purchases": {
            ("User_ID", "Users", "User_ID"),
            ("Wine_ID", "Wines", "Wine_ID")
        },
        "Wishlist": {
            ("User_ID", "Users", "User_ID"),
            ("Wine_ID", "Wines", "Wine_ID")
        }
    }

    for table, expected in expected_foreign_keys.items():
        rows = conn.execute(
            f"PRAGMA foreign_key_list({table})"
        ).fetchall()

        actual = {
            (row["from"], row["table"], row["to"])
            for row in rows
        }

        assert expected.issubset(actual), (
            f"{table} is missing foreign keys: {expected - actual}"
        )

    assert conn.execute(
        "PRAGMA foreign_keys"
    ).fetchone()[0] == 1, "Foreign key enforcement is disabled."


# --------------------------------------------------
# TEST 4: REQUIRED FIELDS AND UNIQUENESS
# --------------------------------------------------

def test_required_fields(conn):
    records = create_test_records(conn)

    assert_rejected(conn, """
        INSERT INTO Countries (Country_Name)
        VALUES (NULL)
    """)

    assert_rejected(conn, """
        INSERT INTO Users (Username, Email, Created_At)
        VALUES (NULL, 'another@example.com', '2026-12-19')
    """)

    assert_rejected(conn, """
        INSERT INTO Producers (Producer_Name)
        VALUES (NULL)
    """)

    assert_rejected(conn, """
        INSERT INTO Wines (Vintage, Producer_ID, Created_At)
        VALUES (2020, ?, '2026-12-19')
    """, (records["producer_id"],))

    assert_rejected(conn, """
        INSERT INTO Grapes (Grape_Name, Color)
        VALUES ('Another Grape', NULL)
    """)


def test_unique_constraints(conn):
    records = create_test_records(conn)

    assert_rejected(conn, """
        INSERT INTO Users (Username, Email, Created_At)
        VALUES ('test_user', 'different@example.com', '2026-12-19')
    """)

    assert_rejected(conn, """
        INSERT INTO Users (Username, Email, Created_At)
        VALUES ('different_user', 'test@example.com', '2026-12-19')
    """)

    assert_rejected(conn, """
        INSERT INTO Countries (Country_Name)
        VALUES ('Test Country')
    """)

    assert_rejected(conn, """
        INSERT INTO Grapes (Grape_Name, Color)
        VALUES ('Test Grape', 'Red')
    """)


# --------------------------------------------------
# TEST 5: WINE VINTAGE AND UNIQUENESS
# --------------------------------------------------

def test_wine_uniqueness(conn):
    records = create_test_records(conn)

    producer_id = records["producer_id"]

    # Duplicate non-vintage wine should be rejected.
    assert_rejected(conn, """
        INSERT INTO Wines (
            Wine_Name, Vintage, Producer_ID, Created_At
        )
        VALUES ('Test NV Wine', NULL, ?, '2026-12-19')
    """, (producer_id,))

    # Add a vintage wine.
    conn.execute("""
        INSERT INTO Wines (
            Wine_Name, Vintage, Producer_ID, Created_At
        )
        VALUES ('Test Vintage Wine', 2020, ?, '2026-12-19')
    """, (producer_id,))

    # Same producer, name, and vintage should be rejected.
    assert_rejected(conn, """
        INSERT INTO Wines (
            Wine_Name, Vintage, Producer_ID, Created_At
        )
        VALUES ('Test Vintage Wine', 2020, ?, '2026-12-19')
    """, (producer_id,))

    # Different vintage should be accepted.
    conn.execute("""
        INSERT INTO Wines (
            Wine_Name, Vintage, Producer_ID, Created_At
        )
        VALUES ('Test Vintage Wine', 2021, ?, '2026-12-19')
    """, (producer_id,))

    # Different vintage is a distinct wine record.
    assert conn.execute("""
        SELECT COUNT(*) FROM Wines
        WHERE Wine_Name = 'Test Vintage Wine'
    """).fetchone()[0] == 2


# --------------------------------------------------
# TEST 6: RATING RULES
# --------------------------------------------------

def test_rating_rules(conn):
    records = create_test_records(conn)

    valid_ratings = [
        1, 1.5, 2, 2.5, 3,
        3.5, 4, 4.5, 5
    ]

    for rating in valid_ratings:
        conn.execute("""
            INSERT INTO Tastings (
                Wine_ID, User_ID, Tasting_Date, Rating
            )
            VALUES (?, ?, ?, ?)
        """, (
            records["wine_id"],
            records["user_id"],
            "2026-12-19",
            rating
        ))

    # An unrated tasting is allowed.
    conn.execute("""
        INSERT INTO Tastings (
            Wine_ID, User_ID, Tasting_Date, Rating
        )
        VALUES (?, ?, ?, NULL)
    """, (
        records["wine_id"],
        records["user_id"],
        "2026-12-19"
    ))

    invalid_ratings = [0, 3.7, 5.5, 6, -1]

    for rating in invalid_ratings:
        assert_rejected(conn, """
            INSERT INTO Tastings (
                Wine_ID, User_ID, Tasting_Date, Rating
            )
            VALUES (?, ?, ?, ?)
        """, (
            records["wine_id"],
            records["user_id"],
            "2026-12-19",
            rating
        ))


# --------------------------------------------------
# TEST 7: PURCHASE RULES
# --------------------------------------------------

def test_purchase_rules(conn):
    records = create_test_records(conn)

    # Valid purchase.
    conn.execute("""
        INSERT INTO Purchases (
            User_ID, Wine_ID, Quantity_Purchased,
            Quantity_Remaining, Purchase_Date, Purchase_Price
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        records["user_id"],
        records["wine_id"],
        3,
        2,
        "2026-12-19",
        4299
    ))

    # Zero purchased quantity.
    assert_rejected(conn, """
        INSERT INTO Purchases (
            User_ID, Wine_ID, Quantity_Purchased,
            Quantity_Remaining, Purchase_Date
        )
        VALUES (?, ?, 0, 0, '2026-12-19')
    """, (records["user_id"], records["wine_id"]))

    # Remaining quantity cannot be negative.
    assert_rejected(conn, """
        INSERT INTO Purchases (
            User_ID, Wine_ID, Quantity_Purchased,
            Quantity_Remaining, Purchase_Date
        )
        VALUES (?, ?, 3, -1, '2026-12-19')
    """, (records["user_id"], records["wine_id"]))

    # Remaining quantity cannot exceed purchased quantity.
    assert_rejected(conn, """
        INSERT INTO Purchases (
            User_ID, Wine_ID, Quantity_Purchased,
            Quantity_Remaining, Purchase_Date
        )
        VALUES (?, ?, 2, 3, '2026-12-19')
    """, (records["user_id"], records["wine_id"]))

    # Negative purchase price.
    assert_rejected(conn, """
        INSERT INTO Purchases (
            User_ID, Wine_ID, Quantity_Purchased,
            Quantity_Remaining, Purchase_Date, Purchase_Price
        )
        VALUES (?, ?, 1, 1, '2026-12-19', -100)
    """, (records["user_id"], records["wine_id"]))

    # Zero remaining inventory is valid.
    conn.execute("""
        INSERT INTO Purchases (
            User_ID, Wine_ID, Quantity_Purchased,
            Quantity_Remaining, Purchase_Date
        )
        VALUES (?, ?, 1, 0, '2026-12-19')
    """, (records["user_id"], records["wine_id"]))


# --------------------------------------------------
# TEST 8: WISHLIST RULES
# --------------------------------------------------

def test_wishlist_rules(conn):
    records = create_test_records(conn)

    conn.execute("""
        INSERT INTO Wishlist (User_ID, Wine_ID, Date_Added)
        VALUES (?, ?, ?)
    """, (
        records["user_id"],
        records["wine_id"],
        "2026-12-19"
    ))

    # Same user cannot add the same wine twice.
    assert_rejected(conn, """
        INSERT INTO Wishlist (User_ID, Wine_ID, Date_Added)
        VALUES (?, ?, ?)
    """, (
        records["user_id"],
        records["wine_id"],
        "2026-12-19"
    ))

    # Another user can wishlist the same wine.
    conn.execute("""
        INSERT INTO Users (Username, Email, Created_At)
        VALUES ('second_user', 'second@example.com', '2026-12-19')
    """)

    second_user_id = conn.execute("""
        SELECT User_ID FROM Users
        WHERE Username = 'second_user'
    """).fetchone()["User_ID"]

    conn.execute("""
        INSERT INTO Wishlist (User_ID, Wine_ID, Date_Added)
        VALUES (?, ?, ?)
    """, (
        second_user_id,
        records["wine_id"],
        "2026-12-19"
    ))


# --------------------------------------------------
# TEST 9: WINE AND GRAPE RELATIONSHIPS
# --------------------------------------------------

def test_wine_grape_relationships(conn):
    records = create_test_records(conn)

    wine_id = records["wine_id"]
    grape_id = records["grape_id"]

    # Valid grape percentage.
    conn.execute("""
        INSERT INTO Wine_Grapes (Wine_ID, Grape_ID, Percentage)
        VALUES (?, ?, ?)
    """, (wine_id, grape_id, 60))

    # Duplicate wine/grape combination rejected.
    assert_rejected(conn, """
        INSERT INTO Wine_Grapes (Wine_ID, Grape_ID, Percentage)
        VALUES (?, ?, ?)
    """, (wine_id, grape_id, 40))

    # Add another grape to the same wine.
    conn.execute("""
        INSERT INTO Grapes (Grape_Name, Color)
        VALUES ('Second Test Grape', 'White')
    """)

    second_grape_id = conn.execute("""
        SELECT Grape_ID FROM Grapes
        WHERE Grape_Name = 'Second Test Grape'
    """).fetchone()["Grape_ID"]

    conn.execute("""
        INSERT INTO Wine_Grapes (Wine_ID, Grape_ID, Percentage)
        VALUES (?, ?, ?)
    """, (wine_id, second_grape_id, 40))

    # Boundary values are valid.
    conn.execute("""
        INSERT INTO Grapes (Grape_Name, Color)
        VALUES ('Third Test Grape', 'Other')
    """)

    third_grape_id = conn.execute("""
        SELECT Grape_ID FROM Grapes
        WHERE Grape_Name = 'Third Test Grape'
    """).fetchone()["Grape_ID"]

    conn.execute("""
        INSERT INTO Wine_Grapes (Wine_ID, Grape_ID, Percentage)
        VALUES (?, ?, ?)
    """, (wine_id, third_grape_id, 0))

    # NULL percentage is allowed when unknown.
    conn.execute("""
        INSERT INTO Grapes (Grape_Name, Color)
        VALUES ('Fourth Test Grape', 'Red')
    """)

    fourth_grape_id = conn.execute("""
        SELECT Grape_ID FROM Grapes
        WHERE Grape_Name = 'Fourth Test Grape'
    """).fetchone()["Grape_ID"]

    conn.execute("""
        INSERT INTO Wine_Grapes (Wine_ID, Grape_ID, Percentage)
        VALUES (?, ?, NULL)
    """, (wine_id, fourth_grape_id))

    # Invalid percentages rejected.
    assert_rejected(conn, """
        INSERT INTO Wine_Grapes (Wine_ID, Grape_ID, Percentage)
        VALUES (?, ?, -1)
    """, (wine_id, fourth_grape_id + 1))

    assert_rejected(conn, """
        INSERT INTO Wine_Grapes (Wine_ID, Grape_ID, Percentage)
        VALUES (?, ?, 101)
    """, (wine_id, fourth_grape_id + 1))


# --------------------------------------------------
# TEST 10: REGIONAL HIERARCHY
# --------------------------------------------------

def test_regional_hierarchy(conn):
    records = create_test_records(conn)

    country_id = records["country_id"]

    # Create a child region under the existing region.
    conn.execute("""
        INSERT INTO Regions (
            Region_Name, Country_ID, Parent_Region_ID, Region_Type
        )
        VALUES (?, ?, ?, ?)
    """, (
        "Test Subregion",
        country_id,
        records["region_id"],
        "Subregion"
    ))

    # Create a second country.
    conn.execute("""
        INSERT INTO Countries (Country_Name)
        VALUES ('Second Test Country')
    """)

    second_country_id = conn.execute("""
        SELECT Country_ID FROM Countries
        WHERE Country_Name = 'Second Test Country'
    """).fetchone()["Country_ID"]

    # A region cannot have a parent in another country.
    assert_rejected(conn, """
        INSERT INTO Regions (
            Region_Name, Country_ID, Parent_Region_ID, Region_Type
        )
        VALUES (?, ?, ?, ?)
    """, (
        "Invalid Cross-Country Region",
        second_country_id,
        records["region_id"],
        "Region"
    ))

    # A region cannot be its own parent.
    assert_rejected(conn, """
        UPDATE Regions
        SET Parent_Region_ID = Region_ID
        WHERE Region_ID = ?
    """, (records["region_id"],))


# --------------------------------------------------
# TEST 11: OPTIONAL FIELDS
# --------------------------------------------------

def test_optional_fields(conn):
    records = create_test_records(conn)

    # Producer location and website can be unknown.
    conn.execute("""
        INSERT INTO Producers (Producer_Name, Region_ID, Website)
        VALUES ('Producer Without Details', NULL, NULL)
    """)

    # Wine region, ABV, style, and description can be unknown.
    conn.execute("""
        INSERT INTO Wines (
            Wine_Name, Vintage, Producer_ID, Region_ID,
            Alcohol_Percentage, Wine_Style, Description, Created_At
        )
        VALUES (?, NULL, ?, NULL, NULL, NULL, NULL, ?)
    """, (
        "Wine Without Details",
        records["producer_id"],
        "2026-12-19T12:00:00Z"
    ))


# --------------------------------------------------
# TEST 12: REFERENTIAL INTEGRITY
# --------------------------------------------------

def test_referential_integrity(conn):
    records = create_test_records(conn)

    user_id = records["user_id"]
    wine_id = records["wine_id"]
    producer_id = records["producer_id"]
    grape_id = records["grape_id"]
    region_id = records["region_id"]

    # Producer cannot reference nonexistent region.
    assert_rejected(conn, """
        INSERT INTO Producers (Producer_Name, Region_ID)
        VALUES ('Invalid Producer', 999999)
    """)

    # Wine cannot reference nonexistent producer.
    assert_rejected(conn, """
        INSERT INTO Wines (Wine_Name, Producer_ID, Created_At)
        VALUES ('Invalid Wine', 999999, '2026-12-19')
    """)

    # Wine cannot reference nonexistent region.
    assert_rejected(conn, """
        INSERT INTO Wines (
            Wine_Name, Producer_ID, Region_ID, Created_At
        )
        VALUES ('Invalid Region Wine', ?, 999999, '2026-12-19')
    """, (producer_id,))

    # Wine/grape relationship requires valid records.
    assert_rejected(conn, """
        INSERT INTO Wine_Grapes (Wine_ID, Grape_ID)
        VALUES (999999, ?)
    """, (grape_id,))

    assert_rejected(conn, """
        INSERT INTO Wine_Grapes (Wine_ID, Grape_ID)
        VALUES (?, 999999)
    """, (wine_id,))

    # Tasting requires valid user and wine.
    assert_rejected(conn, """
        INSERT INTO Tastings (Wine_ID, User_ID, Tasting_Date)
        VALUES (999999, ?, '2026-12-19')
    """, (user_id,))

    # Purchase requires valid user and wine.
    assert_rejected(conn, """
        INSERT INTO Purchases (
            User_ID, Wine_ID, Quantity_Purchased,
            Quantity_Remaining, Purchase_Date
        )
        VALUES (?, 999999, 1, 1, '2026-12-19')
    """, (user_id,))

    # Wishlist requires valid user and wine.
    assert_rejected(conn, """
        INSERT INTO Wishlist (User_ID, Wine_ID, Date_Added)
        VALUES (?, 999999, '2026-12-19')
    """, (user_id,))


# --------------------------------------------------
# TEST 13: DATABASE INTEGRITY
# --------------------------------------------------

def test_database_integrity(conn):
    integrity_result = conn.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]

    assert integrity_result == "ok", (
        f"Database integrity check failed: {integrity_result}"
    )

    foreign_key_violations = conn.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    assert not foreign_key_violations, (
        f"Foreign key violations found: {foreign_key_violations}"
    )


# --------------------------------------------------
# TEST RUNNER
# --------------------------------------------------

def run_all_tests():
    tests = [
        ("Table structure", test_tables_exist),
        ("Primary keys", test_primary_keys),
        ("Foreign keys", test_foreign_keys),
        ("Required fields", test_required_fields),
        ("Unique constraints", test_unique_constraints),
        ("Wine vintage and uniqueness", test_wine_uniqueness),
        ("Rating rules", test_rating_rules),
        ("Purchase rules", test_purchase_rules),
        ("Wishlist rules", test_wishlist_rules),
        ("Wine/grape relationships", test_wine_grape_relationships),
        ("Regional hierarchy", test_regional_hierarchy),
        ("Optional fields", test_optional_fields),
        ("Referential integrity", test_referential_integrity),
        ("Database integrity", test_database_integrity)
    ]

    print("\nWINE EXPLORER DATABASE TEST SUITE")
    print("=" * 45)

    passed = 0

    for test_name, test_function in tests:
        conn = connect_db()

        try:
            test_function(conn)
            passed += 1
            print(f"PASS: {test_name}")

        except Exception as error:
            print(f"FAIL: {test_name}")
            print(f"     {type(error).__name__}: {error}")
            raise

        finally:
            conn.rollback()
            conn.close()

    print("=" * 45)
    print(f"RESULT: {passed}/{len(tests)} tests passed.")
    print("Wine Explorer database verification complete.\n")


if __name__ == "__main__":
    run_all_tests()