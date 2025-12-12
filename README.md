# Organization Management Service (Multi-Tenant)

A FastAPI backend that manages organizations in a **multi-tenant** architecture using **MongoDB**.
- **Master DB** holds organization metadata and admin users.
- Each organization gets a **dynamic collection**: `org_<organization_name_slug>`.

## Features
- Create/Get/Update/Delete Organization
- Admin login with **JWT**
- Password hashing with **bcrypt** (via passlib)
- Dynamic Mongo collection creation per organization
- Clean, modular, class-based service design

## Endpoints
- `POST /org/create` – Create organization & admin
- `GET /org/get?organization_name=...` – Fetch org metadata
- `PUT /org/update` – Update org (can rename org; migrates collection)
- `DELETE /org/delete` – Delete org (requires admin JWT of that org)
- `POST /admin/login` – Login; returns JWT (with admin id and org id)

> Note: Update will create a new collection if `organization_name` changes and migrate data from the old collection, then drop the old one.

## Run Locally

### 1) Environment
Create a `.env` in project root:
```
MONGODB_URI=mongodb://localhost:27017
MASTER_DB_NAME=master_db
JWT_SECRET=please_change_me
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

### 2) Install & Run
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 3) Test with cURL (quick)
```bash
# Create org
curl -X POST http://localhost:8000/org/create -H "Content-Type: application/json" -d '{
 "organization_name": "Acme Corp",
 "email": "admin@acme.com",
 "password": "Admin@123"
}'

# Login
curl -X POST http://localhost:8000/admin/login -H "Content-Type: application/json" -d '{
 "email": "admin@acme.com",
 "password": "Admin@123"
}'

# Get org
curl "http://localhost:8000/org/get?organization_name=Acme Corp"

# Update org name (migrates collection)
curl -X PUT http://localhost:8000/org/update -H "Authorization: Bearer <TOKEN>" -H "Content-Type: application/json" -d '{
 "organization_name": "Acme Corp",
 "new_organization_name": "Acme Global",
 "email": "admin@acme.com",
 "password": "Admin@123"
}'

# Delete org (requires the org admin token)
curl -X DELETE "http://localhost:8000/org/delete?organization_name=Acme Global" -H "Authorization: Bearer <TOKEN>"
```

## Notes
- This project uses **Pydantic v2**.
- Minimal data schema in org collections (you can extend as needed).
- For demo, migration copies all documents from the old collection to the new one.

## High-level Diagram (ASCII)

```
+-------------------+           +---------------------------+
|     FastAPI       |  JWT      |        MongoDB            |
|  Routers/Services +---------->+  master_db                |
|                   |           |  - organizations          |
|  /org/*, /admin/* |           |  - users (admins)         |
+---------+---------+           +------------+--------------+
          |                                   |
          | dynamic collection per org        |
          v                                   v
   org_<slug> (per org)                (created on-demand)
```

##System Architecture Diagram

                           ┌─────────────────────────┐
                           │        FastAPI          │
                           │  Organization Service   │
                           │─────────────────────────│
                           │  • /org/create          │
                           │  • /org/get             │
                           │  • /org/update          │
                           │  • /org/delete          │
                           │  • /admin/login         │
                           └──────────────┬──────────┘
                                          │
                     JWT Auth (Bearer)    │
                                          │
                           ┌──────────────▼───────────────┐
                           │       Pydantic Models         │
                           │  Request / Response Schemas   │
                           └──────────────┬───────────────┘
                                          │
                                          │ Calls
                                          ▼
                           ┌──────────────────────────────┐
                           │        OrgService Class       │
                           │  (Business Logic Layer)       │
                           │──────────────────────────────│
                           │ • validate inputs             │
                           │ • create org + admin          │
                           │ • hash passwords (bcrypt)     │
                           │ • login + JWT creation        │
                           │ • update org + migrate data   │
                           │ • delete org + collections    │
                           └──────────────┬────────────────┘
                                          │
                                          │ Uses Motor (Async MongoDB)
                                          ▼
                         ┌─────────────────────────────────────┐
                         │             MongoDB                 │
                         │          (master_db)                │
                         │─────────────────────────────────────│
                         │ Collections:                        │
                         │   • organizations                   │
                         │   • users                           │
                         │                                     │
                         │ Dynamic Collections (per org):      │
                         │   • org_acme                        │
                         │   • org_acmeglobal                  │
                         │   • org_<organization_name>         │
                         └─────────────────────────────────────┘

##Backend Architecture Diagram
```
┌──────────────────────────────────────────────────────────────┐
│                          FastAPI App                         │
└───────┬──────────────────────────────────────────────────────┘
        │
        ▼
┌──────────────────────────────────────────────────────────────┐
│ Routers                                                      │
│  • auth.py  → /admin/login                                   │
│  • org.py   → /org/create /get /update /delete               │
└───────┬──────────────────────────────────────────────────────┘
        │ Calls
        ▼
┌──────────────────────────────────────────────────────────────┐
│ Services (Business Logic)                                    │
│  • OrgService class                                           │
│     - Create organization                                      │
│     - Create dynamic collection                                │
│     - Save admin (bcrypt hash)                                 │
│     - JWT login                                                │
│     - Update organization + migrate collections                │
│     - Delete organization + collections                        │
└───────┬──────────────────────────────────────────────────────┘
        │ Uses
        ▼
┌──────────────────────────────────────────────────────────────┐
│ Utils                                                         │
│  • slugify organization name                                   │
│  • build dynamic collection names                              │
└───────┬──────────────────────────────────────────────────────┘
        │
        ▼
┌──────────────────────────────────────────────────────────────┐
│ Core                                                          │
│  • config.py → env settings                                   │
│  • security.py → bcrypt & JWT                                 │
└───────┬──────────────────────────────────────────────────────┘
        │
        ▼
┌──────────────────────────────────────────────────────────────┐
│ MongoDB (Motor async driver)                                 │
│  Databases:                                                  │
│   master_db                                                   │
│                                                             │
│  Collections:                                                │
│   • organizations                                             │
│   • users                                                     │
│   • org_<dynamic> (per each tenant)                           │
└──────────────────────────────────────────────────────────────┘
```
##Multi-Tenant Data Flow Diagram

               Client/Swagger UI
                      │
                      ▼
          ┌──────────────────────────┐
          │  POST /org/create        │
          └──────────────┬──────────┘
                         │
                         ▼
          ┌──────────────────────────┐
          │ OrgService               │
          │ - validate name          │
          │ - hash admin password    │
          │ - create metadata        │
          │ - create tenant DB       │
          └───────┬──────────────────┘
                  │ Writes
                  ▼
          ┌──────────────────────────┐
          │ master_db                │
          │ collections:             │
          │  organizations           │
          │  users                   │
          └───────┬──────────────────┘
                  │ Creates
                  ▼
          ┌──────────────────────────┐
          │ org_acme (tenant DB)     │
          │ (or org_<name>)          │
          └──────────────────────────┘

