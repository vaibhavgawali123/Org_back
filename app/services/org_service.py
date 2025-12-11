from typing import Optional
from bson import ObjectId
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.db.mongo import mongo
from app.utils.strings import org_collection_name
from app.core.security import hash_password, verify_password

class OrgService:
    def __init__(self):
        self.db = mongo.master_db()
        self.orgs = self.db["organizations"]
        self.users = self.db["users"]

    async def _get_org_by_name(self, name: str) -> Optional[dict]:
        return await self.orgs.find_one({"name": name})

    async def _get_user_by_email(self, email: str) -> Optional[dict]:
        return await self.users.find_one({"email": email})

    async def create_org(self, organization_name: str, email: str, password: str) -> dict:
        # Ensure unique org name
        existing = await self._get_org_by_name(organization_name)
        if existing:
            raise ValueError("Organization name already exists")

        collection = org_collection_name(organization_name)

        # Create org metadata
        org_doc = {
            "name": organization_name,
            "collection_name": collection,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        }
        res = await self.orgs.insert_one(org_doc)
        org_id = str(res.inserted_id)

        # Create dynamic collection (implicit on first use in Mongo)
        # Optionally ensure it exists by creating an index
        await self.db.create_collection(collection) if collection not in await self.db.list_collection_names() else None

        # Create admin user
        hashed = hash_password(password)
        user_doc = {
            "email": email,
            "hashed_password": hashed,
            "organization_id": org_id,
            "role": "admin",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        }
        await self.users.insert_one(user_doc)

        return {
            "organization_name": organization_name,
            "collection_name": collection,
            "organization_id": org_id,
        }

    async def get_org(self, organization_name: str) -> Optional[dict]:
        org = await self._get_org_by_name(organization_name)
        if not org:
            return None
        return {
            "organization_name": org["name"],
            "collection_name": org["collection_name"],
            "organization_id": str(org["_id"]),
        }

    async def update_org(self, organization_name: str, new_organization_name: Optional[str], email: Optional[str], password: Optional[str], requester_org_id: str) -> dict:
        # Ensure requester belongs to the org being updated
        target = await self._get_org_by_name(organization_name)
        if not target:
            raise ValueError("Organization not found")
        if str(target["_id"]) != requester_org_id:
            raise PermissionError("Not authorized to update this organization")

        update_doc = {"updated_at": datetime.utcnow()}
        old_collection = target["collection_name"]
        new_collection = old_collection

        if new_organization_name and new_organization_name != organization_name:
            # Check name not taken
            existing = await self._get_org_by_name(new_organization_name)
            if existing:
                raise ValueError("New organization name already exists")
            new_collection = org_collection_name(new_organization_name)

            # Create new collection if doesn't exist
            if new_collection not in await self.db.list_collection_names():
                await self.db.create_collection(new_collection)

            # Migrate data (copy all docs)
            old_col = self.db[old_collection]
            new_col = self.db[new_collection]
            cursor = old_col.find({})
            docs = [d async for d in cursor]
            if docs:
                # remove _id to avoid duplicate key error
                for d in docs:
                    d.pop("_id", None)
                if docs:
                    await new_col.insert_many(docs)

            # Drop old collection
            await self.db.drop_collection(old_collection)

            update_doc.update({"name": new_organization_name, "collection_name": new_collection})

        # Update admin credentials if provided
        if email or password:
            # Only update the admin user of this org (assuming single admin for simplicity)
            admin = await self.users.find_one({"organization_id": str(target["_id"]) })
            if admin:
                changes = {"updated_at": datetime.utcnow()}
                if email:
                    changes["email"] = email
                if password:
                    changes["hashed_password"] = hash_password(password)
                await self.users.update_one({"_id": admin["_id"]}, {"$set": changes})

        await self.orgs.update_one({"_id": target["_id"]}, {"$set": update_doc})
        after = await self.orgs.find_one({"_id": target["_id"]})
        return {
            "organization_name": after["name"],
            "collection_name": after["collection_name"],
            "organization_id": str(after["_id"]),
        }

    async def delete_org(self, organization_name: str, requester_org_id: str) -> bool:
        target = await self._get_org_by_name(organization_name)
        if not target:
            raise ValueError("Organization not found")
        if str(target["_id"]) != requester_org_id:
            raise PermissionError("Not authorized to delete this organization")

        # Drop dynamic collection
        collection = target["collection_name"]
        if collection in await self.db.list_collection_names():
            await self.db.drop_collection(collection)

        # Remove users and org metadata
        await self.users.delete_many({"organization_id": str(target["_id"]) })
        await self.orgs.delete_one({"_id": target["_id"]})

        return True

    async def validate_admin_credentials(self, email: str, password: str) -> Optional[dict]:
        user = await self._get_user_by_email(email)
        if not user:
            return None
        if not verify_password(password, user["hashed_password"]):
            return None
        # Return payload needing org_id and admin id
        return {"admin_id": str(user["_id"]), "organization_id": user["organization_id"]}
