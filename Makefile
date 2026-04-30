install:
	pip install -r requirements.txt
update-companies:
	cd simple && python update_companies.py
fetch:
	cd simple && python main.py
report:
	cd simple && python generate_report_vn.py
