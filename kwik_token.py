import re 
import time
import requests as r
from requests.exceptions import ConnectionError, Timeout, RequestException
from urllib3.exceptions import ProtocolError
from http.client import RemoteDisconnected

s=r.session()
def step_2(s,seperator,base=10):
    mapped_range="0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ+/"
    numbers=mapped_range[0:base]
    max_iter=0
    for index,value in enumerate(s[::-1]):
        max_iter += int(value if value.isdigit() else 0) * (seperator**index)
    mid = ''
    while max_iter > 0:
        mid = numbers[int(max_iter % base)] + mid
        max_iter = (max_iter - (max_iter % base)) / base
    return mid or '0'


def step_1(data,key,load,seperator):
    payload = ""
    i=0
    seperator=int(seperator)
    load=int(load)
    while i<len(data):
        s=""
        while (data[i]!=key[seperator]):
            s += data[i]
            i += 1
        for index,value in enumerate(key):
            s = s.replace(value,str(index))
        payload += chr(int(step_2(s,seperator,10))-load)
        i  += 1
    payload=re.findall(r'action="([^\"]+)" method="POST"><input type="hidden" name="_token"\s+value="([^\"]+)',payload)[0]
    return payload

def get_dl_link(link:str, max_retries=5):
    """
    Get download link from kwik.cx with retry logic for connection errors.
    
    Parameters:
    link (str): The kwik.cx URL
    max_retries (int): Maximum number of retry attempts (default: 5)
    
    Returns:
    str: The final download URL
    """
    retry_count = 0
    last_exception = None
    
    while retry_count < max_retries:
        try:
            # First request: GET the page
            resp = s.get(link, timeout=(10, 30))
            resp.raise_for_status()
            
            # Extract the obfuscated data
            matches = re.findall(r'\("(\S+)",\d+,"(\S+)",(\d+),(\d+)', resp.text)
            if not matches:
                raise ValueError(f"Could not extract obfuscated data from response for {link}")
            
            data, key, load, seperator = matches[0]
            url, token = step_1(data=data, key=key, load=load, seperator=seperator)
            
            # Second request: POST to get redirect
            post_data = {"_token": token}
            headers = {'referer': link}
            resp = s.post(url=url, data=post_data, headers=headers, allow_redirects=False, timeout=(10, 30))
            resp.raise_for_status()
            
            if "location" not in resp.headers:
                raise ValueError(f"No location header in response for {link}")
            
            return resp.headers["location"]
            
        except (ConnectionError, ProtocolError, RemoteDisconnected, Timeout) as e:
            last_exception = e
            retry_count += 1
            if retry_count < max_retries:
                wait_time = min(2 ** retry_count, 60)  # Exponential backoff, max 60 seconds
                print(f"Connection error getting download link (attempt {retry_count}/{max_retries}): {str(e)}")
                print(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
            else:
                print(f"Failed to get download link after {max_retries} attempts: {str(e)}")
                raise
        except (ValueError, KeyError, IndexError) as e:
            # These are parsing errors, don't retry
            print(f"Error parsing response for {link}: {str(e)}")
            raise
        except RequestException as e:
            last_exception = e
            retry_count += 1
            if retry_count < max_retries:
                wait_time = min(2 ** retry_count, 60)
                print(f"Request error getting download link (attempt {retry_count}/{max_retries}): {str(e)}")
                print(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
            else:
                print(f"Failed to get download link after {max_retries} attempts: {str(e)}")
                raise
    
    # Should never reach here, but just in case
    if last_exception:
        raise last_exception
    raise Exception(f"Failed to get download link for {link} after {max_retries} attempts")