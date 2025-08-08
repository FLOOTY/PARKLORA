# Accessing Data for the PARKLORA/INDOORLORA Project

## 1. SSH Connection to the Remote Server

Open a terminal and connect using the following command:

```sh
ssh hyjnesha1@hyjnesha.uni-pr.edu -p 9001
```

SSH password: **Hyjnesha1984%**

super user access : ```sh
sudo su 
``` 

---

## 2. Access the Project Folders

After connecting, navigate to the desired folder:

```sh
cd PARKLORA
```
or
```sh
cd INDOORLORA
```

---

## 3. View Data in MongoDB (iot and chirpstack databases)

Start the MongoDB shell:

```sh
mongosh
```

### To use the 'chirpstack' database:
```javascript
use chirpstack
show collections
```
To view data (example for ml_uplinks collection):
```javascript
db.ml_uplinks.find().limit(10)
```

### To use the 'iot' database:
```javascript
use iot
show collections
```
To view data (example for a collection):
```javascript
db.<collection_name>.find().limit(10)
```
Replace `<collection_name>` with the actual collection name you see from `show collections`.

---

## 4. View Data in the CSV Files (for both projects)

While in the PARKLORA or INDOORLORA folder, use:

```sh
column -s, -t < ml_uplinks.csv | less -S
```
- `column -s, -t`: displays the CSV as a readable table
- `less -S`: allows horizontal scrolling

To access CSV file for the iot project (for example, `sensor_data.csv` in INDOORLORA):

```sh
cd INDOORLORA
column -s, -t < sensor_data.csv | less -S
```

Or for chirpstack (in PARKLORA):

```sh
cd PARKLORA
column -s, -t < ml_uplinks.csv | less -S
```

---

## 5. Useful Command Summary

- SSH connection: `ssh hyjnesha1@hyjnesha.uni-pr.edu -p 9001`
- MongoDB access: `mongosh`, then `use chirpstack` or `use iot`, then `show collections` and `db.<collection>.find()`
- Readable CSV view: `column -s, -t < ml_uplinks.csv | less -S` (in the correct folder)

---

**Note:** Make sure you are in the correct folder (`PARKLORA` or `INDOORLORA`) to access the corresponding project CSV files for mongodb you don't need to be in any specific folder.