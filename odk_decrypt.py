#!/usr/bin/env python3
import os
import argparse
import base64
import hashlib
import xml.etree.ElementTree as ET
from cryptography.hazmat.primitives import padding, hashes
from cryptography.hazmat.primitives.asymmetric import padding as asymmetric_padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms
from cryptography.hazmat.decrepit.ciphers import modes
from cryptography.hazmat.primitives.serialization import load_pem_private_key

def parse_submission_xml(xml_path):
    """Parses the XML submission layout universally."""
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
    except Exception as e:
        raise RuntimeError(f"Failed to parse XML file: {e}")

    base64_enc_key = None
    instance_id = None
    media_files = []

    if 'instanceID' in root.attrib:
        instance_id = root.attrib['instanceID']

    for elem in root.iter():
        local_tag = elem.tag.split('}')[-1]
        if local_tag == 'base64EncryptedKey' and elem.text:
            base64_enc_key = elem.text.strip()
            print(f"    [Info] base64EncryptedKey: {base64_enc_key}")
        elif local_tag == 'instanceID' and elem.text:
            instance_id = elem.text.strip()
            print(f"    [Info] instanceID: {instance_id}")
        elif local_tag == 'file':
            file_name = elem.text.strip()
            if file_name:
                media_files.append(file_name)
                print(f"    [Info] encrypted media asset: '{file_name}'")
        elif local_tag == 'encryptedXmlFile':
            xml_filename = elem.text.strip()
            print(f"    [Info] encrypted submission XML: '{xml_filename}'")

    if not base64_enc_key:
        raise ValueError("Missing required ODK metadata element: <base64EncryptedKey> not found.")
    if not instance_id:
        raise ValueError("Missing required ODK metadata element: <instanceID> not found.")
    if not xml_filename:
        raise ValueError("Missing required encrypted submission XML: <encryptedXmlFile> not found.")
    return base64_enc_key, instance_id, media_files, xml_filename

def decrypt_symmetric_key(encrypted_sym_key_b64, private_key_pem_path):
    """
    Decrypts the asymmetric block using the ODK mandated OAEP SHA-256 configuration.
    Maps exactly to Java's RSA/NONE/OAEPWithSHA256AndMGF1Padding.
    """
    with open(private_key_pem_path, "rb") as key_file:
        private_key = load_pem_private_key(key_file.read(), password=None)
    
    sanitized_b64 = "".join(encrypted_sym_key_b64.split())
    encrypted_sym_key = base64.b64decode(sanitized_b64)
    
    # Critical Fix: OAEP padding configuration with SHA-256 and MGF1 SHA-256
    sym_key = private_key.decrypt(
        encrypted_sym_key,
        asymmetric_padding.OAEP(
            mgf=asymmetric_padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    
    print(f"    [Info] Successfully decrypted ODK session envelope.")
    print(f"    [Info] Key size: {len(sym_key)} bytes ({len(sym_key)*8} bits)")
    return sym_key

def derive_ivs(instance_id, sym_key, total_files):
    """Generates the unique sequence of Initialization Vectors (IVs) via Java signed bytes."""
    hasher = hashlib.md5()
    hasher.update(instance_id.encode('utf-8'))
    hasher.update(sym_key)
    base_seed = [b if b < 128 else b - 256 for b in hasher.digest()]
    
    iv_list = []
    for counter in range(total_files):
        index = counter % 16
        val = base_seed[index] + 1
        if val > 127: val = -128
        base_seed[index] = val
        unsigned_bytes = bytes([b if b >= 0 else b + 256 for b in base_seed])
        iv_list.append(unsigned_bytes)
    return iv_list

def decrypt_odk_file(encrypted_file_bytes, sym_key, iv):
    """Decrypts individual files using ODK's strict AES-CFB configuration."""
    cipher = Cipher(algorithms.AES(sym_key), modes.CFB(iv))
    decryptor = cipher.decryptor()
    padded_plaintext = decryptor.update(encrypted_file_bytes) + decryptor.finalize()
    
    unpadder = padding.PKCS7(128).unpadder()
    try:
        return unpadder.update(padded_plaintext) + unpadder.finalize()
    except ValueError:
        raise ValueError("Unpadding block match collision.")

def main():
    parser = argparse.ArgumentParser(description="Official Spec ODK Data Block Decryption Pipeline.")
    parser.add_argument("-k", "--key", required=True, help="Path to your RSA Private Key (.pem).")
    parser.add_argument("-s", "--submission", required=True, help="Path to your primary XML submission manifest.")
    parser.add_argument("-o", "--output", required=True, help="Destination directory.")
    args = parser.parse_args()

    submission_dir = os.path.dirname(os.path.abspath(args.submission))

    print("[*] Parsing ODK XML structure manifest...")
    try:
        enc_key_b64, instance_id, media_files, core_enc_filename = parse_submission_xml(args.submission)
    except Exception as e:
        print(f"[-] XML Parse Error: {e}")
        return

    #core_enc_filename = "submission.enc"
    #base_xml_name = os.path.basename(args.submission)
    #potential_enc_name = base_xml_name.replace('.xml', '.enc')
    #if os.path.exists(os.path.join(submission_dir, potential_enc_name)):
    #    core_enc_filename = potential_enc_name

    all_target_files = media_files + [core_enc_filename]

    print("[*] Decrypting asymmetric session token...")
    try:
        sym_key = decrypt_symmetric_key(enc_key_b64, args.key)
    except Exception as e:
        print(f"[-] RSA Failure: {e}. Confirm private key integrity.")
        return

    iv_pool = derive_ivs(instance_id, sym_key, len(all_target_files))
    os.makedirs(args.output, exist_ok=True)

    print("[*] Running sequential AES decryption block chain...")
    success = True
    for idx, filename in enumerate(all_target_files):
        source_file_path = os.path.join(submission_dir, filename)
        if not os.path.exists(source_file_path):
            print(f"    [-] Missing sequential asset: {filename}")
            success = False
            continue

        with open(source_file_path, "rb") as f:
            encrypted_data = f.read()

        try:
            decrypted_data = decrypt_odk_file(encrypted_data, sym_key, iv_pool[idx])
            output_filename = "submission_decrypted.xml" if filename == core_enc_filename else os.path.splitext(filename)[0]
            
            with open(os.path.join(args.output, output_filename), "wb") as f_out:
                f_out.write(decrypted_data)
            print(f"    [+] Decrypted asset [{idx+1}/{len(all_target_files)}]: {output_filename}")
        except Exception as e:
            print(f"    [-] Processing failed for '{filename}': {e}")
            success = False

    if success:
        print(f"[+] All assets successfully decrypted! Decrypted submission XML and media saved to: {args.output}")

if __name__ == "__main__":
    main()

