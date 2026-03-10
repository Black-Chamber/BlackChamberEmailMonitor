import requests
import time
import logging

class M365Instance:
    def __init__(self, config):
        self.tenant_id = config.azure['tenant_id']
        self.client_id = config.azure['client_id']
        self.client_secret = config.azure['client_secret']
        self.api_mgmt_url = "https://reports.office365.com/ecp/reportingwebservice/reporting.svc/MessageTrace"

    def get_oauth_token(self):
        url = f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token"
        data = {
            'grant_type': 'client_credentials',
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'scope': 'https://outlook.office365.com/.default'
        }
        resp = requests.post(url, data=data, timeout=30)
        resp.raise_for_status()
        return resp.json()['access_token']

    def perform_lookup(self, start_time, end_time):
        token = self.get_oauth_token()

        # Format times as M365 expects (ISO 8601 with Z for UTC)
        # Ensure start_time/end_time are treated as UTC if naive, or converted to UTC
        # For simplicity, assuming caller provides UTC times or aware times.
        # We manually format to ensure 'Z' suffix as per some Microsoft APIs preference.
        start_str = start_time.strftime('%Y-%m-%dT%H:%M:%SZ')
        end_str = end_time.strftime('%Y-%m-%dT%H:%M:%SZ')

        filter_str = f"StartDate eq datetime'{start_str}' and EndDate eq datetime'{end_str}'"

        headers = {
            'Authorization': f"Bearer {token}",
            'Accept': 'application/json'
        }

        results = []

        # Initial request
        next_link = self.api_mgmt_url
        params = {'$filter': filter_str}

        while next_link:
            retries = 0
            response = None

            while retries < 5:
                try:
                    if params:
                        response = requests.get(next_link, headers=headers, params=params, timeout=30)
                        params = None # Clear params for subsequent next_link requests
                    else:
                        # next_link usually contains the query parameters for pagination
                        response = requests.get(next_link, headers=headers, timeout=30)

                    if response.status_code == 429 or response.status_code >= 500:
                        retries += 1
                        time.sleep(retries)
                        continue
                    break
                except requests.RequestException as e:
                    logging.info(f"Backing off due to {e}")
                    retries += 1
                    time.sleep(retries)

            if not response:
                raise RuntimeError("API request failed after retries")

            if response.status_code != 200:
                 raise RuntimeError(f"API request failed with status {response.status_code}: {response.text}")

            try:
                data = response.json()
            except ValueError:
                 raise RuntimeError(f"Failed to parse JSON response: {response.text}")

            results.extend(data.get('value', []))
            next_link = data.get('@odata.nextLink')

        return results
