#!/usr/bin/env python3
"""
Usage (briefcase API):
odk_decrypyt_all.py -s https://kobotoolbox.org -u username -p password -f formid -k path/to/PrivateKey.pem

Usage (KPI):
odk_decrypyt_all.py -s https://kobotoolbox.org -u username -p password -f formid -k path/to/PrivateKey.pem --kpi
or
odk_decrypyt_all.py -s https://kobotoolbox.org -t a1b2c3d4e5f6g7h8i9 -f formid -k path/to/PrivateKey.pem --kpi
"""

import argparse
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
import requests
from requests.auth import HTTPBasicAuth

ns = {'odk': 'http://opendatakit.org/submissions'}

def get_args():
    parser = argparse.ArgumentParser(description="Download and decrypt all the submissions and attachments for a form using the OpenRosa Briefcase API.")
    
    # Required
    parser.add_argument("-s", "--server", required=True, help="OpenRosa server URL (e.g. https://kc.kobotoolbox.org).")
    parser.add_argument("-f", "--formid", required=True, help="OpenRosa formList formID.")
    parser.add_argument("-k", "--key", required=True, help="Path to RSA private key .pem file.")

    parser.add_argument("-u", "--username", default=None, help="OpenRosa server username or ODK Central email.")
    parser.add_argument("-p", "--password", default=None, help="OpenRosa server password.")
    parser.add_argument("-t", "--token", default=None, help="KoboToolbox KPI token; skips username+password login.")
    
    # Optional
    parser.add_argument("-o", "--output-dir", default="./submissions", help="Parent directory under which to save each submission.")
    parser.add_argument("--num-entries", type=int, default=100, help="Page size for submissionList request (default: 100).")
    parser.add_argument("--kpi", action="store_true", help="Use KoboToolbox KPI instead of OpenRosa Briefcase API")
    return parser.parse_args()


# -----------------------------------------------------------------------------
# OpenRosa Briefcase routines
# -----------------------------------------------------------------------------

def get_instance_ids(session, server, formid, num_entries):
    """Page through /view/submissionList using resumptionCursor to get list of all instanceIDs."""
    url = f"{server}/view/submissionList"

    params = {"formId": formid, "numEntries": num_entries}
    instance_ids = []
    cursor = None # dont include cursor on initial call
    while True:
        if cursor:
            params["cursor"] = cursor

        resp = session.get(url, params=params)
        resp.raise_for_status()
        root = ET.fromstring(resp.content)
        
        #ET.indent(root)
        #print(ET.tostring(root, encoding='unicode'))
        
        # Retrieve all instanceIDs from <idList>
        ids = [ # list comprehension
            id.text # element
            for id in root.findall('odk:idList/odk:id', ns) # iterator
            if id.text.strip() # condition: ignore empty id strings
        ]
        #print(f"adding {len(ids)} submissions")
        instance_ids.extend(ids)
 
        # Check for additional pages
        next_cursor = root.find('odk:resumptionCursor',ns)
        if next_cursor is None or next_cursor.text == cursor:
            break # if no resumptionCursor or unchanged then no more pages
        cursor = next_cursor.text

    return instance_ids


def get_submission_manifest(session, server, formid, instance_id, sub_dir):
    """Call /view/downloadSubmission to retrieve and save the encrypted submission's manifest.xml."""
    url = f"{server}/view/downloadSubmission"
    query = f"{formid}[@version=null and @uiVersion=null]/data[@key={instance_id}]"

    resp = session.get(url, params={"formId": query})
    resp.raise_for_status()
    
    #root = ET.fromstring(resp.content)
    #ET.indent(root)
    #print(ET.tostring(root, encoding='unicode'))
    
    os.makedirs(sub_dir, exist_ok=True)
    with open(os.path.join(sub_dir, "manifest.xml"), "wb") as f:
        f.write(resp.content)
    return resp.content # return manifest as it will be scanned for mediaFiles


def get_submission_media(session, manifest, sub_dir):
    """OpenRosa Briefcase API returns all mediaFiles and their download URL in the manifest"""
    root = ET.fromstring(manifest)
    
    # Get the URL and target filename for each encrypted mediaFile
    for media in root.findall('odk:mediaFile', ns):
        filename = media.find('odk:filename',ns).text.strip()
        url = media.find('odk:downloadUrl', ns).text.strip()
        download_file(session, url, os.path.join(sub_dir, filename))
    

# -----------------------------------------------------------------------------
# KPI routines
# -----------------------------------------------------------------------------

def authenticate_kpi(session, server):
    """Authenticate to KoboToolbox to retrieve KPI token."""
    url = f"{server}/token/"
    resp = session.get(url, params={"format": "json"})
    resp.raise_for_status()
    return resp.json().get("token")


def get_instance_ids_kpi(session, server, formid, num_entries):
    """Page through /api/v2/assets/{formid}/data/ to get list of all instanceIDs."""
    url = f"{server}/api/v2/assets/{formid}/data/"
    
    instance_ids = []
    start = 0
    while True:
        resp = session.get(url, params={"format": "json", "fields": '["_uuid"]', "start": start, "limit": num_entries})
        resp.raise_for_status()
        
        ids = [ # list comprehension
            result["_uuid"] # element
            for result in resp.json()["results"] # iterator
            if result["_uuid"].strip() # condition: ignore empty id strings
        ]
        #print(f"adding {len(ids)} submissions")
        instance_ids.extend(ids)
        
        if len(ids) < num_entries:
            break # if none returned or fewer than page size then no more pages
        start += num_entries

    return instance_ids


def get_submission_manifest_kpi(session, server, formid, instance_id, sub_dir):
    """Call /api/v2/assets/{formid}/data/{instance_id} to retrieve and save the encrypted submission's manifest.xml."""
    url = f"{server}/api/v2/assets/{formid}/data/{instance_id}.xml"

    resp = session.get(url)
    resp.raise_for_status()
    
    #root = ET.fromstring(resp.content)
    #ET.indent(root)
    #print(ET.tostring(root, encoding='unicode'))

    os.makedirs(sub_dir, exist_ok=True)
    with open(os.path.join(sub_dir, "manifest.xml"), "wb") as f:
        f.write(resp.content)
    return resp.content


def get_submission_media_kpi(session, manifest, sub_dir, server, formid, instance_id):
    """KPI does *not* enumerate mediaFiles with their respective download URL in the manifest, so fetch this info via submission attachments."""
    url = f"{server}/api/v2/assets/{formid}/data/{instance_id}/"
    
    resp = session.get(url, params={"format": "json", "fields": '["_attachments"]'})
    resp.raise_for_status()
    
    # Get the URL and target filename for each encrypted attachment; this will include the encrytped submission.xml.enc
    for media in resp.json()["_attachments"]:
        filename = media["media_file_basename"]
        url = media["download_url"]
        download_file(session, url, os.path.join(sub_dir, filename))


# -----------------------------------------------------------------------------
# Common routines
# -----------------------------------------------------------------------------

def download_file(session, url, path):
    filename = os.path.basename(path)
    if os.path.exists(path):
        print(f"  Skipping existing file: {filename}")
        return

    print(f"  Downloading {filename}...")
    resp = session.get(url, stream=True)
    resp.raise_for_status()

    with open(path, "wb") as f:
        for chunk in resp.iter_content(chunk_size=8192):
            f.write(chunk)
                
                                    
def run_decrypt(sub_dir, decrypt, key_path):
    """Run odk_decrypt.py inside the submission subdirectory containing all the files."""
    cmd = ["python3", decrypt, "-k", key_path, "-s", "manifest.xml", "-o", "."]
    print(f"  Running decrypt: '{' '.join(cmd)}' from {sub_dir}")
    try:
        subprocess.run(cmd, cwd=sub_dir, check=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"  [WARNING] Decryption failed for {sub_dir}: exit code {e.returncode}", file=sys.stderr)
        return False
    except OSError as e:
        print(f"  [WARNING] Cannot execute {decrypt}: {e}", file=sys.stderr)
        return False


if __name__ == "__main__":
    # Check for presence of the decrypt script - must in same directory as this!
    script_dir = os.path.dirname(os.path.abspath(__file__))
    decrypt = os.path.join(script_dir, "odk_decrypt.py")
    if not os.path.isfile(decrypt):
        print(f"[ERROR] Decrypt script not found at: {decrypt}", file=sys.stderr)
        sys.exit(1)

    args = get_args()
    key = os.path.abspath(args.key)
    if not os.path.isfile(key):
        print(f"[ERROR] Private Key file not found: {key}", file=sys.stderr)
        sys.exit(1)

    session = requests.Session()
    session.headers.update({"X-OpenRosa-Version": "1.0"})
    session.auth = HTTPBasicAuth(args.username, args.password)
    
    if args.kpi:
        token = args.token or authenticate_kpi(session, args.server.rstrip('/'))
        #print(token)
        session.headers.update({"Authorization": f"Token {token}"})
        session.auth = None

    # Fetch list of submissions
    print(f"Fetching submission list for formID '{args.formid}'...")
    if args.kpi:
        instance_ids = get_instance_ids_kpi(session, args.server.rstrip('/'), args.formid, args.num_entries)
    else:
        instance_ids = get_instance_ids(session, args.server.rstrip('/'), args.formid, args.num_entries)
    print(f"Found {len(instance_ids)} submissions")

    # Enumerate thru submissions to download and decrypt each submission's encrypted media files
    warnings = []
    errors = []
    for idx, instance_id in enumerate(instance_ids, start=1):
        print(f"\n[{idx}/{len(instance_ids)}] Processing submission {instance_id}")

        try:
            print(f"  Downloading manifest.xml...")
            sub_dir = os.path.join(args.output_dir, instance_id.lower().removeprefix('uuid:'))
            if args.kpi:
                manifest = get_submission_manifest_kpi(session, args.server.rstrip('/'), args.formid, instance_id, sub_dir)
            else:
                manifest = get_submission_manifest(session, args.server.rstrip('/'), args.formid, instance_id, sub_dir)
        except Exception as e:
            print(f"  [ERROR] Failed to download manifest for submission {instance_id}: {e}", file=sys.stderr)
            errors.append(instance_id)
            continue # dont bother decrypting anything if manifest download failed
        
        try:
            if args.kpi:
                get_submission_media_kpi(session, manifest, sub_dir, args.server.rstrip('/'), args.formid, instance_id)
            else:
                get_submission_media(session, manifest, sub_dir) # briefcase manifest already has everything we need so no further API calls required
        except Exception as e:
            print(f"  [ERROR] Failed to download all media for submission {instance_id}: {e}", file=sys.stderr)
            errors.append(instance_id)
            continue # dont bother decrypting anything if missing media because it will fail anyway

        # All submission files retrieved, so now try to decrypt everything
        if not run_decrypt(sub_dir, decrypt, key):
            warnings.append(inst_id)

    print("\nDone.")
    if warnings:
        print(f"\n[WARNING] Decryption failed for {len(warnings)} submissions:", file=sys.stderr)
        for id in warnings:
            print(f"  - {id}", file=sys.stderr)

    if errors:
        print(f"\n[ERROR] Download failed for {len(errors)} submissions:", file=sys.stderr)
        for id in errors:
            print(f"  - {id}", file=sys.stderr)
        sys.exit(1)
