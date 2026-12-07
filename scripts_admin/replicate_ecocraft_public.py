"""Clone the public EcoCraft demonstration database into your own MongoDB."""

import argparse
from contextlib import ExitStack
from getpass import getpass
from hashlib import sha256
import os
import re

PUBLIC_SOURCE_URI = os.environ.get("ECOCRAFT_SOURCE_URI", "").strip()
PUBLIC_SOURCE_DB = "ecocraft"

COLLECTIONS = ("users", "products", "cart", "orders", "reviews")


def database_name(name):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,63}", name) or name.lower() in {"admin", "local", "config"}:
        raise argparse.ArgumentTypeError("Use a project database name with letters, digits, underscores or hyphens.")
    return name


def snapshot(db, include_documents):
    from bson.codec_options import CodecOptions
    from bson.raw_bson import RawBSONDocument

    metadata = {entry["name"]: entry for entry in db.list_collections()}
    result = {}
    for name in COLLECTIONS:
        if metadata.get(name, {}).get("type") != "collection":
            raise ValueError(f"{db.name}.{name} is missing or is not a collection.")

        collection = db[name]
        indexes = {}
        for index in collection.list_indexes():
            spec = dict(index)
            spec.pop("ns", None)
            spec["key"] = list(spec["key"].items())
            indexes[spec["name"]] = spec

        state = {"options": metadata[name].get("options", {}), "indexes": indexes}
        if include_documents:
            raw = collection.with_options(codec_options=CodecOptions(document_class=RawBSONDocument))
            digest = sha256()
            count = 0
            with raw.find().sort("_id", 1).collation({"locale": "simple"}) as cursor:
                for document in cursor:
                    digest.update(document.raw)
                    count += 1
            state.update(count=count, digest=digest.hexdigest())
        else:
            state["count"] = collection.count_documents({})
        result[name] = state
    return result


def differences(left, right):
    return [
        f"{name}: {field}"
        for name in COLLECTIONS
        for field in left[name]
        if left[name][field] != right[name].get(field)
    ]


def require_empty(db):
    names = db.list_collection_names()
    if names:
        raise ValueError(f"Destination {db.name!r} already contains collections. Choose a fresh database.")


def copy_collection(source, destination, name, schema, bypass_validation):
    from bson.codec_options import CodecOptions
    from bson.raw_bson import RawBSONDocument
    from pymongo import IndexModel

    options = dict(schema["options"])
    # MongoDB creates the _id index when the collection is created.
    target = destination.create_collection(name, check_exists=False, **options)
    indexes = []
    for index_name, spec in schema["indexes"].items():
        if index_name == "_id_":
            continue
        index_options = {key: value for key, value in spec.items() if key != "key"}
        indexes.append(IndexModel(spec["key"], **index_options))
    if indexes:
        target.create_indexes(indexes)

    raw = source[name].with_options(codec_options=CodecOptions(document_class=RawBSONDocument))
    insert_options = {"bypass_document_validation": True} if bypass_validation else {}
    batch = []
    count = 0
    with raw.find().batch_size(100) as cursor:
        for document in cursor:
            batch.append(document)
            if len(batch) == 100:
                target.insert_many(batch, **insert_options)
                count += len(batch)
                batch.clear()
        if batch:
            target.insert_many(batch, **insert_options)
            count += len(batch)
    print(f"Copied {name}: {count} documents.", flush=True)


def replicate(args, source, destination):
    require_empty(destination)
    baseline = snapshot(source, args.apply)
    for name, info in baseline.items():
        print(f"{name}: {info['count']} documents, {len(info['indexes'])} indexes, "
              f"validator={'present' if info['options'].get('validator') else 'absent'}")
    if not args.apply:
        print("Preview complete. Add --apply to create the destination copy.")
        return

    require_empty(destination)
    try:
        for name, info in baseline.items():
            print(f"Copying {name}...", flush=True)
            copy_collection(source, destination, name, info, args.bypass_document_validation)

        changed = differences(baseline, snapshot(source, True))
        if changed:
            raise RuntimeError("Source changed during copying. Pause writes and rerun into a fresh target: "
                               + ", ".join(changed))
        copied = snapshot(destination, True)
        mismatches = differences(baseline, copied)
        if mismatches:
            raise RuntimeError("Verification differs for " + ", ".join(mismatches))
        if set(destination.list_collection_names()) != set(COLLECTIONS):
            raise RuntimeError("Unexpected collections appeared in the destination.")
    except (Exception, KeyboardInterrupt):
        print("The destination may contain a partial copy. Inspect it before using it.")
        raise

    print(f"Verified {source.name} -> {destination.name}: five collections, BSON data, "
          "collection options/validators, and index definitions match.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target-db", type=database_name, default="ecocraft_copy")
    parser.add_argument("--apply", action="store_true", help="Write the copy into an empty target database.")
    parser.set_defaults(bypass_document_validation=False)
    args = parser.parse_args()

    try:
        from pymongo import MongoClient
        from pymongo.errors import PyMongoError
    except ImportError:
        parser.exit(1, "Install PyMongo with: python -m pip install pymongo\n")

    if not PUBLIC_SOURCE_URI.startswith("mongodb+srv://"):
        parser.exit(1, "Set ECOCRAFT_SOURCE_URI to the authorized read-only MongoDB source URI.\n")

    try:
        destination_uri = os.environ.get("ECOCRAFT_TARGET_URI") or getpass("Target MongoDB URI: ").strip()
        if not destination_uri:
            raise ValueError("Enter your target MongoDB URI.")
        with ExitStack() as stack:
            source = stack.enter_context(MongoClient(PUBLIC_SOURCE_URI, serverSelectionTimeoutMS=10000))
            destination = stack.enter_context(MongoClient(destination_uri, serverSelectionTimeoutMS=10000))
            replicate(args, source[PUBLIC_SOURCE_DB], destination[args.target_db])
    except PyMongoError as exc:
        code = getattr(exc, "code", None)
        message = str((getattr(exc, "details", None) or {}).get("errmsg", "")).lower()
        if code == 18 or "bad auth" in message or "authentication failed" in message:
            hint = "Authentication failed. Check the database username, password, and Atlas cluster."
        elif code == 121:
            hint = "A source document failed the copied validation rules."
        elif code == 13 or "not authorized" in message:
            hint = "Check permissions on the source and target databases."
        else:
            hint = "Check connectivity, cluster settings, and database permissions."
        parser.exit(1, f"MongoDB check failed ({type(exc).__name__}, code={code}). {hint}\n")
    except KeyboardInterrupt:
        parser.exit(130, "Copy interrupted.\n")
    except (OSError, ValueError, RuntimeError, EOFError, argparse.ArgumentTypeError) as exc:
        parser.exit(1, f"Stopped: {exc}\n")


if __name__ == "__main__":
    main()
