import json
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from attribute_finder.resources import (
    get_company_equity,
    get_company_list,
    get_invested_companies,
    get_recommend_price,
)

company_file_name = os.path.join(os.path.dirname(__file__), 'companies.json')
ALWAYS_INCLUDE_EQUITY = 5000  # tỷ VND


def store_company_list():
    with open(company_file_name, 'r') as f:
        data = json.load(f)
        old_all_company = data['all_company']
        old_invested_company = data['invested_company']
        old_extended_company = data['extended_company']

    invested_company = get_invested_companies()
    # Universe filter — tuned for ~1B VND portfolio, 1-2 year horizon.
    #   min_equity     = 1000 tỷ VND book equity   (skip micro-caps)
    #   min_volume     = 100 triệu VND/day         (need ≥100M/d to enter/exit a 50M position)
    #   min_free_float = 2 %                       (skip locked-up state-owned)
    # Adjust if portfolio size differs (see docstring of get_company_list).
    all_company = get_company_list(
        min_equity=1000,
        min_volume=100,
        min_free_float=2.0,
    )

    # Extended = liquid universe stocks not already invested, kept if they have a
    # recent CTCK target price OR are large (book equity >= ALWAYS_INCLUDE_EQUITY tỷ VND)
    # — large caps should not drop out just because broker coverage lapsed.
    extended_company = []
    for c in all_company:
        if c not in invested_company:
            predict = get_recommend_price(c)
            if predict > 0 or get_company_equity(c) >= ALWAYS_INCLUDE_EQUITY:
                extended_company.append(c)

    new_invested_company = [c for c in invested_company.keys() if c not in old_invested_company]
    new_all_company = [c for c in all_company if c not in old_all_company]
    new_extended_company = [c for c in extended_company if c not in old_extended_company]
    removed_invested_company = [c for c in old_invested_company.keys() if c not in invested_company]
    removed_all_company = [c for c in old_all_company if c not in all_company]
    removed_extended_company = [c for c in old_extended_company if c not in extended_company]

    if new_invested_company:
        print('New invested company:', new_invested_company)
    if new_all_company:
        print('New all company:', new_all_company)
    if new_extended_company:
        print('New extended company:', new_extended_company)
    if removed_invested_company:
        print('Removed invested company:', removed_invested_company)
    if removed_all_company:
        print('Removed all company:', removed_all_company)
    if removed_extended_company:
        print('Removed extended company:', removed_extended_company)

    with open(company_file_name, 'w') as f:
        json.dump({
            'all_company': all_company,
            'invested_company': invested_company,
            'extended_company': extended_company,
        }, f)

    print(f'Saved {len(all_company)} companies to {company_file_name}')


if __name__ == '__main__':
    store_company_list()
