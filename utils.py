import fnmatch
import itertools
import json
import os
import time
import logging
from typing import Set

import requests

log = logging.getLogger(__name__)

# Region codes are the parent regions (Local Zones and Wavelength Zones excluded) listed in
# the AWS Price List region index:
#   https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/current/region_index.json
# Display names are from botocore's endpoint data (the `description` of each region):
#   https://github.com/boto/botocore/blob/develop/botocore/data/endpoints.json
# The China (cn-*) regions are not in the global price list; their prices are published
# separately at https://pricing.cn-north-1.amazonaws.com.cn/.
REGIONS = {
    'af-south-1': 'Africa (Cape Town)',
    'ap-east-1': 'Asia Pacific (Hong Kong)',
    'ap-east-2': 'Asia Pacific (Taipei)',
    'ap-northeast-1': 'Asia Pacific (Tokyo)',
    'ap-northeast-2': 'Asia Pacific (Seoul)',
    'ap-northeast-3': 'Asia Pacific (Osaka)',
    'ap-south-1': 'Asia Pacific (Mumbai)',
    'ap-south-2': 'Asia Pacific (Hyderabad)',
    'ap-southeast-1': 'Asia Pacific (Singapore)',
    'ap-southeast-2': 'Asia Pacific (Sydney)',
    'ap-southeast-3': 'Asia Pacific (Jakarta)',
    'ap-southeast-4': 'Asia Pacific (Melbourne)',
    'ap-southeast-5': 'Asia Pacific (Malaysia)',
    'ap-southeast-6': 'Asia Pacific (New Zealand)',
    'ap-southeast-7': 'Asia Pacific (Thailand)',
    'ca-central-1': 'Canada (Central)',
    'ca-west-1': 'Canada West (Calgary)',
    'cn-north-1': 'China (Beijing)',
    'cn-northwest-1': 'China (Ningxia)',
    'eu-central-1': 'Europe (Frankfurt)',
    'eu-central-2': 'Europe (Zurich)',
    'eu-north-1': 'Europe (Stockholm)',
    'eu-south-1': 'Europe (Milan)',
    'eu-south-2': 'Europe (Spain)',
    'eu-west-1': 'Europe (Ireland)',
    'eu-west-2': 'Europe (London)',
    'eu-west-3': 'Europe (Paris)',
    'il-central-1': 'Israel (Tel Aviv)',
    'me-central-1': 'Middle East (UAE)',
    'me-south-1': 'Middle East (Bahrain)',
    'mx-central-1': 'Mexico (Central)',
    'sa-east-1': 'South America (Sao Paulo)',
    'us-east-1': 'US East (N. Virginia)',
    'us-east-2': 'US East (Ohio)',
    'us-gov-east-1': 'AWS GovCloud (US-East)',
    'us-gov-west-1': 'AWS GovCloud (US-West)',
    'us-west-1': 'US West (N. California)',
    'us-west-2': 'US West (Oregon)',
}


def download_or_read_cached_json(url, cache_filename, max_age=86400):
    if os.path.isfile(cache_filename) and (time.time() - os.stat(cache_filename).st_mtime) < max_age:
        log.info(f'Using cached {cache_filename}')
        with open(cache_filename) as infp:
            return json.load(infp)

    log.info(f'Requesting {url}')
    resp = requests.get(url)
    resp.raise_for_status()
    data = resp.json()
    os.makedirs(os.path.dirname(os.path.realpath(cache_filename)), exist_ok=True)
    with open(cache_filename, 'wb') as outfp:
        outfp.write(resp.content)
    return data


def get_region_names() -> Set[str]:
    return set(REGIONS.keys())


def get_price_list(region, offer):
    return download_or_read_cached_json(
        url=f'https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/{offer}/current/{region}/index.json',
        cache_filename=f'cache/aws-prices-{region}-{offer}.cache.json',
    )


def get_first_dict_value(d):
    return next(iter(d.values()))


def wildcard_filter(values, patterns):
    return itertools.chain(*((value for value in values if fnmatch.fnmatch(value, pattern)) for pattern in patterns))


def wildcard_match(value, patterns):
    return any(fnmatch.fnmatch(value, pat) for pat in patterns)
