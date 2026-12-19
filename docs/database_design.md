# Wine Explorer — Database Design

## 1. Project Overview

Wine Explorer uses a relational database to maintain a shared catalog of wines and producers while allowing individual users to manage their own tasting histories, purchases, inventories, and wishlists.

## 2. Database Design Principles

- **Normalization:** Minimize redundant information and maintain data integrity.
- **Referential Integrity:** Use primary and foreign keys to maintain relationships between tables.
- **Multi-user Support:** Separate shared wine catalog information from personal user records.
- **Scalability:** Design the initial database so it can eventually migrate from SQLite to PostgreSQL.
- **Flexibility:** Allow optional information when details are unknown or unavailable.

## 3. Entities

### Shared Catalog

1. Countries
2. Regions
3. Producers
4. Wines
5. Grapes
6. Wine_Grapes

### User-Specific Records

7. Users
8. Tastings
9. Purchases
10. Wishlist

## 4. Key Design Decisions

- Each wine record represents a specific vintage. Non-vintage wines may have a NULL vintage.
- Each wine must reference exactly one producer.
- A wine may have multiple grape varieties.
- Wine and grape relationships are maintained through the Wine_Grapes junction table.
- Countries and regions are maintained separately.
- Regions support hierarchical relationships through a self-referencing foreign key.
- Producer locations and wine origins are tracked independently.
- Tasting ratings use a 1–5 scale with half-star increments.
- Purchase records represent individual acquisitions.
- Inventory quantities are tracked at the purchase-lot level.
- Users cannot add the same wine to their wishlist more than once.
- Shared catalog records are independent of individual users' tasting and purchase histories.

5. Table Specifications
1. Users
| Column | Data Type | Key / Constraint | Required |
|---|---|---|---|
| User_ID | INTEGER | PK | Yes |
| Username | TEXT | UNIQUE | Yes |
| Email | TEXT | UNIQUE | Yes |
| Created_At | TEXT | ISO 8601 datetime | Yes |
2. Countries
| Column | Data Type | Key / Constraint | Required |
|---|---|---|---|
| Country_ID | INTEGER | PK | Yes |
| Country_Name | TEXT | UNIQUE | Yes |
3. Regions
| Column | Data Type | Key / Constraint | Required |
|---|---|---|---|
| Region_ID | INTEGER | PK | Yes |
| Region_Name | TEXT | | Yes |
| Country_ID | INTEGER | FK → Countries | Yes |
| Parent_Region_ID | INTEGER | FK → Regions | No |
| Region_Type | TEXT | | Yes |
4. Producers
| Column | Data Type | Key / Constraint | Required |
|---|---|---|---|
| Producer_ID | INTEGER | PK | Yes |
| Producer_Name | TEXT | | Yes |
| Region_ID | INTEGER | FK → Regions | No |
| Website | TEXT | | No |
| Description | TEXT | | No |
5. Wines
| Column | Data Type | Key / Constraint | Required |
|---|---|---|---|
| Wine_ID | INTEGER | PK | Yes |
| Wine_Name | TEXT | | Yes |
| Vintage | INTEGER | NULL allowed for NV | No |
| Producer_ID | INTEGER | FK → Producers | Yes |
| Region_ID | INTEGER | FK → Regions | No |
| Alcohol_Percentage | REAL | Between 0 and 100 | No |
| Wine_Style | TEXT | | No |
| Description | TEXT | | No |
| Created_At | TEXT | ISO 8601 datetime | Yes |
6. Grapes
| Column | Data Type | Key / Constraint | Required |
|---|---|---|---|
| Grape_ID | INTEGER | PK | Yes |
| Grape_Name | TEXT | UNIQUE | Yes |
| Color | TEXT | Red, White, Pink, Other | Yes |
| Description | TEXT | | No |
7. Wine_Grapes
| Column | Data Type | Key / Constraint | Required |
|---|---|---|---|
| Wine_ID | INTEGER | PK, FK → Wines | Yes |
| Grape_ID | INTEGER | PK, FK → Grapes | Yes |
| Percentage | REAL | Between 0 and 100 | No |
8. Tastings
| Column | Data Type | Key / Constraint | Required |
|---|---|---|---|
| Tasting_ID | INTEGER | PK | Yes |
| Wine_ID | INTEGER | FK → Wines | Yes |
| User_ID | INTEGER | FK → Users | Yes |
| Tasting_Date | TEXT | ISO 8601 date | Yes |
| Rating | REAL | 1–5, half-star increments | No |
| Aroma | TEXT | | No |
| Flavor | TEXT | | No |
| Acidity | TEXT | | No |
| Tannins | TEXT | | No |
| Body | TEXT | | No |
| Finish | TEXT | | No |
| General_Notes | TEXT | | No |
9. Purchases
| Column | Data Type | Key / Constraint | Required |
|---|---|---|---|
| Purchase_ID | INTEGER | PK | Yes |
| User_ID | INTEGER | FK → Users | Yes |
| Wine_ID | INTEGER | FK → Wines | Yes |
| Quantity_Purchased | INTEGER | Minimum 1 | Yes |
| Quantity_Remaining | INTEGER | Between 0 and Quantity_Purchased | Yes |
| Purchase_Date | TEXT | ISO 8601 date | Yes |
| Purchase_Price | INTEGER | Price in cents | No |
| Purchase_Location | TEXT | | No |
| Notes | TEXT | | No |
10. Wishlist
| Column | Data Type | Key / Constraint | Required |
|---|---|---|---|
| Wishlist_ID | INTEGER | PK | Yes |
| User_ID | INTEGER | FK → Users | Yes |
| Wine_ID | INTEGER | FK → Wines | Yes |
| Date_Added | TEXT | ISO 8601 date | Yes |
| Notes | TEXT | | No |