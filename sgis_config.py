import os
import json

jsonpath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
with open(jsonpath, "r", encoding="utf-8-sig") as f:
    config = json.load(f)

dbServer = config["dbServer"]
dbPort = config["dbPort"]
db = config["db"]
dbUser = config["dbUser"]
dbPass = config["dbPass"]
jobsPath = config["jobsPath"]
estimatesPath = config["estimatesPath"]
reportsPath = config["reportsPath"]
wwwURL = config["wwwURL"]
wwwRootFolder = config["wwwRootFolder"]
potreeConverter = config["potreeConverter"]