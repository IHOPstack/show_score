# About
This project is designed to streamline the process of adjucitaing, scoring, and . It can be used by any number of scorers on any number of segments within a show. The use cases range from three judges of school talent show, to a large audience screen testing each scene of a film.

# Installation
1. Install poetry by running `<package_manager> install poetry` via pip, conda, or your favorite python package manager.
2. From within the repo run `poetry install` to download the dependencies.

# Usage
- To start the api server, run `fastapi dev --reload ./show_score/main.py`
- You can now test the individual endpoints with robust documentation at <fastapi provided port>/dzocs

The functionalities regarding physical scorecards, such as scanning and analyzing, are not currently robust enough to handle any format outside of the specific scorecard provided at tests/fu_test_files in accordance with the csv provided at show_score/data/_A FU 1 Show list - Sheet1.csv. The text may be changed in the scorecard and csv (not either, but both), but must still adhere to the current format.

Previously written tests can be ran by running `pytest` in the terminal from the top level.