install:
	pip install -r requirements.txt
fetch:
	cd simple && python main.py
report:
	cd simple && python generate_report_vn.py
