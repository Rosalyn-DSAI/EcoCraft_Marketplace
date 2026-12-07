# Copy the EcoCraft MongoDB Database

Use [replicate_ecocraft_public.py](../scripts_admin/replicate_ecocraft_public.py) to copy EcoCraft's public dataset to your own MongoDB Atlas cluster. The script copies documents, indexes, and validation rules for five collections: `users`, `products`, `cart`, `orders`, and `reviews`. It preserves the original document IDs and references between collections.

The script requires Python, PyMongo, an authorized read-only URI for the EcoCraft source database, and a MongoDB connection string for your destination cluster. Database URIs are supplied through environment variables and are not stored in the repository.

## 1. Set up your destination MongoDB Atlas cluster

1. Sign in to [MongoDB Atlas](https://cloud.mongodb.com/). Choose **Projects → New Project** to create a project, then go to **Database → Create** to deploy a cluster. You can also use an existing cluster.
2. In your destination project, go to **Security → Database & Network Access → Database Users** and create a database user. Under **Specific Privileges**, select **`readWrite`**, enter `ecocraft_copy` as the database name, and leave the collection field blank.
3. In **your destination Atlas project**, go to **IP Access List → Add IP Address → Add Current IP Address** to allow your current network to connect to your cluster. The EcoCraft source project already has a `0.0.0.0/0` rule, so you do not need to register your IP with EcoCraft.
4. On your destination cluster, choose **Connect → Drivers**. Copy the connection string and replace the username and password placeholders with your database user's credentials. This is your destination URI.

The commands below use `ecocraft_copy` as the destination database name. The script creates the database and its collections during the copy, so you can leave it uncreated in Atlas.

## 2. Configure access and preview the copy

Obtain the authorized read-only source URI from the EcoCraft database maintainer. In PowerShell, set it for the current terminal session:

```powershell
$env:ECOCRAFT_SOURCE_URI = 'mongodb+srv://<source-username>:<source-password>@<source-cluster>/'
```

Do not commit either database URI to source control. Open PowerShell in the repository directory. Make sure Python is installed. The first command installs PyMongo, the script's only additional Python dependency. Skip it if PyMongo is already installed. The next command runs the preview:

```powershell
python -m pip install pymongo
python .\scripts_admin\replicate_ecocraft_public.py --target-db ecocraft_copy
```

At the `Target MongoDB URI:` prompt, paste your destination URI and press Enter. The terminal hides the input. A successful preview lists statistics for all five collections and ends with `Preview complete`. The preview makes no writes.

## 3. Copy and verify

```powershell
python .\scripts_admin\replicate_ecocraft_public.py --target-db ecocraft_copy --apply
```

Enter your destination URI again. When you see `Verified ecocraft -> ecocraft_copy`, the script has verified that the documents, indexes, and validation rules match the source. Refresh **Data Explorer** in your destination project to see `ecocraft_copy` and its five collections.

If the destination database already contains collections, choose an empty database, grant your destination database user `readWrite` on it, and use its name in `--target-db`. If the connection fails, check the destination cluster address, database username and password, and the destination project's IP Access List.
