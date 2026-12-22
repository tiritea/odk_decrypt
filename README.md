# ODK Submission Decryption
This project provides the basic python tools for decrypting [ODK encrypted forms](https://docs.getodk.org/encrypted-forms/), as submitted from either [ODK Collect](https://play.google.com/store/apps/details?id=org.odk.collect.android) and derivatives like [KoboCollect](https://play.google.com/store/apps/details?id=org.koboc.collect.android), or submitted from [Kobotoolbox Web Forms](https://support.kobotoolbox.org/data_through_webforms.html) (aka [Enketo](https://enketo.org/)).

Historically, the [ODK Briefcase](https://github.com/getodk/briefcase) java app had to be used to decrypt these submissions [unless you are using [ODK Central project-managed encryption](https://docs.getodk.org/central-encryption/#central-encryption-modes)], but `briefcase` has been sunset for some time and is not longer maintained. The `odk_decrypt` python tool lets you decrypt a submission's primary XML data file and any associated submission attachments, after having downloaded the encrypted submission manifest and all the media files listed therein. Decryption occurs entirely locally, so *un*encrypted data is never transmitted over a network. Obviously, you must possess the original **private key** that was used to encrypt the submissions in the first place, as specified in the original XLSForm **settings** sheet's **public_key** field.

`odk_decrypt` has also been successfully tested decrypting encrypted submission files pulled directly off a physical device running the KoboCollect or ODK Collect app ([via adb](https://docs.getodk.org/collect-adb/#downloading-forms-to-your-computer)). So in that sense it can be used to recover *encrypted* submissions off devices, in a pinch.

### Prerequisites
- Python 3.12+
- pip install cryptography

## Encrypting submissions
A full description of how to enable encrypted forms is documented online; eg
- https://support.kobotoolbox.org/encrypting_forms.html
- https://docs.getodk.org/encrypted-forms/#defining-an-encrypted-form

But briefly the process is...

### 1. Generate the encryption keys (macOS)
```bash
# Generate key pair (PEM = Privacy-Enhanced Mail, containing both the private and public cryptographic keys)
openssl genrsa -out MyPrivateKey.pem 2048

# Extract just the public key
openssl rsa -in MyPrivateKey.pem -inform PEM -out MyPublicKey.pem -outform PEM -pubout

cat MyPublicKey.pem

-----BEGIN PUBLIC KEY-----
MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAmdqxRcStQB+miLpGr9Ax
jd6H/eTQqKjzJApOEZyObMHphVl37uUz7pqOHMgLW9zUtTkkmhTofBUtoDQb7p5l
aLrmPbVhIrz2k0WyxWmiXqMkRQxDB1UpSZUsm23rmkfb0DR9U7ImOMgJi/44q1UW
eP+s3nRm/U1u2IZuxqjnFQS0CfVPbtpr5CVxETbAetRI5tyiX3wNvWxv7tFEVCOn
wK4ttQZ8H0AhXgc8dq9uyhgWakd4b5fBiTqmk3KTidw31pQSSP7ZCSYTE1eNWffL
o6BdWt4h8Vwb7WqPJ9iNOCba9bumLbVeVXINLcDe/3xNAVq5CeqLFP7Ivg4YebC6
bwIDAQAB
-----END PUBLIC KEY-----

# strip off the headers and line breaks
cat MyPublicKey.pem | grep -v '^-' | tr -d '\n'

MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAmdqxRcStQB+miLpGr9Axjd6H/eTQqKjzJApOEZyObMHphVl37uUz7pqOHMgLW9zUtTkkmhTofBUtoDQb7p5laLrmPbVhIrz2k0WyxWmiXqMkRQxDB1UpSZUsm23rmkfb0DR9U7ImOMgJi/44q1UWeP+s3nRm/U1u2IZuxqjnFQS0CfVPbtpr5CVxETbAetRI5tyiX3wNvWxv7tFEVCOnwK4ttQZ8H0AhXgc8dq9uyhgWakd4b5fBiTqmk3KTidw31pQSSP7ZCSYTE1eNWffLo6BdWt4h8Vwb7WqPJ9iNOCba9bumLbVeVXINLcDe/3xNAVq5CeqLFP7Ivg4YebC6bwIDAQAB
```

### 2. Add the public key to your XLSForm
Next, copy the raw public key string into your XLSForm **settings** sheet under the **public_key** column
<img width="790" height="477" alt="Screenshot 2026-12-17 at 8 55 57 AM" src="https://github.com/user-attachments/assets/7e0de528-6800-4958-a2fa-030adef3e7ea" />
<img width="790" height="477" alt="Screenshot 2026-12-17 at 8 57 23 AM" src="https://github.com/user-attachments/assets/5cbf2efb-dbc6-4b1d-b827-bcd412ee4c0f" />

Please note it is *not* required to set the optional **submission_url** settings field, as mentioned in some docs.

### 3. Deploy and submit data with Collect or Enketo
When you fill in an encrypted form using Collect or Enketo, the submission XML containing the primary submission data will be encrypted with the form's **public_key** prior to transmission, along with any associated attachments such as photos or files. The server - KoboToolbox, ODK Aggregate, ODK Central, Ona, etc - will only store the _encrypted_ files; these files must therefore be retrieved off the server and decrypted to recover the original data and attachments.

## Downloading encrypted submissions (briefcase API)
How you retrieve encrypted submissions off your server will depend on your specific server's APIs. Servers like KoboToolbox and ODK Aggregate support the so-called legacy 'briefcase API' for enumerating and downloading submissions, whereas other servers like ODK Central have their own custom [REST API](https://docs.getodk.org/central-api-submission-management/#submission-management) endpoints for this.

Below describes the steps to download a *single* encrypted submission via the [briefcase API](https://docs.getodk.org/briefcase-api/#briefcase-aggregate-api); specifically, using the [`view/submissionList`](https://docs.getodk.org/briefcase-api/#get-view-submissionlist) and [`view/downloadSubmission`](https://docs.getodk.org/briefcase-api/#get-view-downloadsubmission) API endpoints. I'm using command-line `curl` here but any suitable http client, scripting language or [Postman](https://www.postman.com/) can equally be used. It is relatively simple to extend this to download and decrypt *all* the submissions for an encrypted project.

### 1. Get the formID
First, you need to determine the **formID** of the encrypted form using the OpenRosa [`formList`](https://docs.getodk.org/openrosa-form-list/#form-list-api) API endpoint:
```bash
API='https://kc.kobotoolbox.org'
USERID='myuserid'
PASSWORD='mypassword'

curl -s -u "$USERID:$PASSWORD" $API/formList | xmllint --format -
<?xml version="1.0" encoding="utf-8"?>
<xforms xmlns="http://openrosa.org/xforms/xformsList">
  ...
  <xform>
    <formID>aBpTbgLJmJrShXUYiDjZkv</formID>
    <name>Encrypted_Form_with_Attachments</name>
    <majorMinorVersion>1 (2026-12-14 23:18:05)</majorMinorVersion>
    <version>1 (2026-12-14 23:18:05)</version>
    <hash>md5:c072a3f41a0e20395cba9057eaf909b7</hash>
    <descriptionText>Encrypted_Form_with_Attachments</descriptionText>
    <downloadUrl>https://kc.kobotoolbox.org/forms/4458412/form.xml</downloadUrl>
    <manifestUrl>https://kc.kobotoolbox.org/xformsManifest/4458412</manifestUrl>
  </xform>
</xforms>

FORMID='aBpTbgLJmJrShXUYiDjZkv' 
```
(`xmllint` is just an optional built-in macOS tool to pretty-print XML)

In KoboToolbox you can also determine the **formID** directly from the project URL; eg
<img width="1497" height="711" alt="Screenshot 2026-12-17 at 9 11 50 AM" src="https://github.com/user-attachments/assets/85959b29-f1a8-458d-8a61-ab8fe7b330a6" />

### 2. Get the submissionID
Having obtained the correct **formID**, you can then fetch the list of (encrypted) submissions to that form:
```bash
curl -s -u "$USERID:$PASSWORD" "$API/view/submissionList?formId=$FORMID" | xmllint --format -

<?xml version="1.0"?>
<idChunk xmlns="http://opendatakit.org/submissions">
  <idList>
    <id>uuid:752ada6b-3a92-4891-b6c7-5720c59cd1e9</id>
    <id>uuid:34fbfeef-ddbd-497a-a7ce-ca2e1c199e36</id>
    <id>uuid:34afbb9d-e8c0-415f-ad12-a1b73b588bbb</id>
    <id>uuid:a89b0c8b-ffda-4f93-adfd-bc5520f6e1b1</id>
  </idList>
  <resumptionCursor>936021809</resumptionCursor>
</idChunk>

SUBMISSIONID='uuid:752ada6b-3a92-4891-b6c7-5720c59cd1e9'
```

NB: To download and decrypt *all* the encrypted submissions for a form just iterate thru this `<idList>`

### 3. Download encrypted submission manifest
Having obtained the **submissionID** for a desired encrypted submission, it can be download off the server:
```bash
curl -s -u "$USERID:$PASSWORD" -o manifest.xml --globoff "$API/view/downloadSubmission?formId=$FORMID""[@version=null%20and%20@uiVersion=null]/data[@key=$SUBMISSIONID]"
```
(`--globoff` is just needed to tell curl to ignore the [] square brackets in the URL)

This will download the *encrypted* submission off your server; however, this file does not contain any actual submission data - encrypted or otherwise - but rather it is a _manifest_ pointing to all the actual encrypted files comprising that submission:
```bash
cat manifest.xml | xmllint --format -

<?xml version="1.0" encoding="UTF-8"?>
<submission xmlns="http://opendatakit.org/submissions" xmlns:orx="http://openrosa.org/xforms">
  <data>
    <data id="aBpTbgLJmJrShXUYiDjZkv" version="1 (2026-12-14 23:18:05)" encrypted="yes" instanceID="uuid:752ada6b-3a92-4891-b6c7-5720c59cd1e9" submissionDate="2026-12-14T23:28:41.530581+00:00">
      <base64EncryptedKey>hssdg97xLLxkxm7aQt/1Z24PYePZ23PkKPzx9x/94aLhejSUXKyTdgWuvyP4fA1UPoFsODOhTBM5hxcISqMMooTwEffmAmVbNBcvRMGVEsQii7Gf7B/plLgzN+V0nLfYZHML49/6/ow1xM8WICg/Ng351TqAChPrCXQyw0snxnXjpf67O/dSL1WJObBt6pjYWYpW53iFqECywCVYq2Sowmi2uxq+2f2Yt3g2oZ9w4ZH8IbuM7K9yhyBM+8uZ+3kmaqmqkaoGUbUlmwqA9FCxk44FIEiCeyfosP/zDqB0pQ/VpXHStuQTMPMPxgoHj3gDE1wjH0tfaeViwgzLsBxlIw==</base64EncryptedKey>
      <orx:meta xmlns:orx="http://openrosa.org/xforms">
        <orx:instanceID>uuid:752ada6b-3a92-4891-b6c7-5720c59cd1e9</orx:instanceID>
      </orx:meta>
      <media>
        <file>1797290561646.jpg.enc</file>
      </media>
      <media>
        <file>1797290865749.pdf.enc</file>
      </media>
      <encryptedXmlFile>submission.xml.enc</encryptedXmlFile>
      <base64EncryptedElementSignature>h4DstLoHFGVxAMifMDNFj75xG69gqw0BoBSfpIw2pAU5ri2HWI0dBFxpKoaXnrv9t8eP1Ql381eW8WxTR1jjPJN3rGcNLN0Ct4Fr+mvdgz8XyQANpLwyFZSiDYa4tVEBFC9iqoiAguf4FOGa0ZaMTVKUukY0aabcLpUDg27jiGYX5Wjq0SFWeYbUAgM2UJb2eU5L1voYO+04XmGBp39rLJwziJU3pU6PUzAiFbM9QHQHci4ME5quq4kc0McSMRSXxLDd/h+WzUOqZI9QGqCFu4QYFQa2QMIdo42sF+b/2yYvpLAQKrxII3UsUs/5D/xWpYkCj3qAFoM+aaa6vIycjw==</base64EncryptedElementSignature>
    </data>
  </data>
  <mediaFile>
    <filename>1797290561646.jpg.enc</filename>
    <hash>md5:0e3f2f9fbad433accc20b84ce8006f02</hash>
    <downloadUrl>https://kc.kobotoolbox.org/attachment/briefcase/attRmx5DdY4GAoTtXRuYRUck</downloadUrl>
  </mediaFile>
  <mediaFile>
    <filename>1797290865749.pdf.enc</filename>
    <hash>md5:cf3c6955fa3ce56c9e70f5c3732485e2</hash>
    <downloadUrl>https://kc.kobotoolbox.org/attachment/briefcase/attK4gLyTQLBbj43FXo5Ymqq</downloadUrl>
  </mediaFile>
  <mediaFile>
    <filename>submission.xml.enc</filename>
    <hash>md5:bae2b92461f631826761272adab73a38</hash>
    <downloadUrl>https://kc.kobotoolbox.org/attachment/briefcase/att7f9nd3aQZsNzNuQCAfLpG</downloadUrl>
  </mediaFile>
</submission>
```

As shown above, this (single) encrypted submission consists of 3 files:
1. **1797290561646.jpg.enc** - encrypted image attachment (JPEG)
2. **1797290865749.pdf.enc** - encrypted document attachment (PDF)
3. **submission.xml.enc** - encrypted submission XML file containing the primary submission data

As per the [ODK encryption specification](https://getodk.github.io/xforms-spec/encryption.html#content-encryption), the file containing the primary encrypted submission XML data will always be listed last, although it may not necessarily be called **submission.xml.enc**. It can also be identified from the `<data><data>...<encryptedXmlFile>` element:
```
<encryptedXmlFile>submission.xml.enc</encryptedXmlFile>
```

### 4. Download encrypted submission files
The manifest contains the list of the encrypted files and a **downloadUrl** to fetch them. You can use any suitable tool to download these files, but they **MUST** all be saved using the same **filename** as specified in the manifest, otherwise decryption will fail! For example, to fetch them using curl:
```bash
FILENAME='submission.xml.enc'
FILEURL='https://kc.kobotoolbox.org/attachment/briefcase/att7f9nd3aQZsNzNuQCAfLpG'

curl -s -u "$USERID:$PASSWORD" -o $FILENAME -L $FILEURL
```
(`-L` is used to tell curl to follow redirects)

Do the same to download *all* the other mediaFiles listed in the **manifest.xml**. For example, the following is a simple `zsh` script (using [`xq`](https://formulae.brew.sh/formula/xq) for XML parsing) that will scan the **manifest.xml** and fetch all the files:
```bash
COUNT=$( xq --xml-force-list mediaFile ".submission.mediaFile | length" manifest.xml )
for ((I=0; I<$COUNT; I++)); do
    FILENAME=$( xq --xml-force-list mediaFile ".submission.mediaFile[$I].filename" manifest.xml  | xargs )
    FILEURL=$( xq --xml-force-list mediaFile ".submission.mediaFile[$I].downloadUrl" manifest.xml  | xargs )
    echo "Downloading $FILEURL to $FILENAME..."
    curl -s -u "$USERID:$PASSWORD" -o $FILENAME -L $FILEURL
done

ls *.enc
1797290561646.jpg.enc	1797290865749.pdf.enc	submission.xml.enc
```
Note, the **manifest.xml** also contains an MD5 `<hash>` for each encrypted file that you can use to optionally verify each downloaded file is valid; if it isn't, decrypting the file will almost certainly fail!
```bash
md5 submission.xml.enc
MD5 (submission.xml.enc) = bae2b92461f631826761272adab73a38
```

## Decrypt the submission
After you have fetched *all* the files associated with the submission, and saved them locally under their correct filename, you can now run `odk_decrypt.py` to process all the submission's files in the **manifest.xml** and decrypt them in the correct order.
```bash
python3 ../odk_decrypt.py -k ./MyPrivateKey.pem -s ./manifest.xml -o ./

[*] Parsing ODK XML structure manifest...
    [Info] base64EncryptedKey: hssdg97xLLxkxm7aQt/1Z24PYePZ23PkKPzx9x/94aLhejSUXKyTdgWuvyP4fA1UPoFsODOhTBM5hxcISqMMooTwEffmAmVbNBcvRMGVEsQii7Gf7B/plLgzN+V0nLfYZHML49/6/ow1xM8WICg/Ng351TqAChPrCXQyw0snxnXjpf67O/dSL1WJObBt6pjYWYpW53iFqECywCVYq2Sowmi2uxq+2f2Yt3g2oZ9w4ZH8IbuM7K9yhyBM+8uZ+3kmaqmqkaoGUbUlmwqA9FCxk44FIEiCeyfosP/zDqB0pQ/VpXHStuQTMPMPxgoHj3gDE1wjH0tfaeViwgzLsBxlIw==
    [Info] instanceID: uuid:752ada6b-3a92-4891-b6c7-5720c59cd1e9
    [Info] encrypted media asset: '1797290561646.jpg.enc'
    [Info] encrypted media asset: '1797290865749.pdf.enc'
    [Info] encrypted submission XML: 'submission.xml.enc'
[*] Decrypting asymmetric session token...
    [Info] Successfully decrypted ODK session envelope.
    [Info] Key size: 32 bytes (256 bits)
[*] Running sequential AES decryption block chain...
    [+] Decrypted asset [1/3]: 1797290561646.jpg
    [+] Decrypted asset [2/3]: 1797290865749.pdf
    [+] Decrypted asset [3/3]: submission_decrypted.xml
[+] All assets successfully decrypted! Decrypted submission XML and media saved to: ./
```
(`-k` original private key , `-s` submission manifest XML, `-o` destination directory to save decrypted versions of each file)

After a successful decryption, you should have an *un*encrypted submission XML file containing all the original submission data in plaintext (called **XXX_decrypted.xml**), along with a decrypted versions of every attachment that was part of the original submission; eg
```bash
cat submission_decrypted.xml | xmllint --format -

<?xml version="1.0" encoding="UTF-8"?>
<aBpTbgLJmJrShXUYiDjZkv xmlns:ev="http://www.w3.org/2001/xml-events" xmlns:orx="http://openrosa.org/xforms" xmlns:odk="http://www.opendatakit.org/xforms" xmlns:h="http://www.w3.org/1999/xhtml" xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:jr="http://openrosa.org/javarosa" id="aBpTbgLJmJrShXUYiDjZkv" version="1 (2026-12-14 23:18:05)">
  <formhub>
    <uuid>852ca981c8be490faaff4896627310fb</uuid>
  </formhub>
  <name>Test from KoboCollect</name>
  <isParent>0</isParent>
  <photo>1797290561646.jpg</photo>
  <doc>1797290865749.pdf</doc>
  <__version__>vwwaPoQLG23F8ULT6Aesyr</__version__>
  <meta>
    <instanceID>uuid:752ada6b-3a92-4891-b6c7-5720c59cd1e9</instanceID>
  </meta>
</aBpTbgLJmJrShXUYiDjZkv>
```

<img width="306" height="408" alt="1797290561646" src="https://github.com/user-attachments/assets/727586dd-fe3b-41d3-b725-50269b3797dd" />

[1797290865749.pdf](https://github.com/user-attachments/files/36358917/1797290865749.pdf)

## Testing status
`odk_decrypt.py` has been tested against encrypted submissions coming from:

| Client | Version | Status |
| :--- | :---: | :---: |
| KoboCollect | v2026.3.5 | :white_check_mark: |
| KoboCollect | v2025.3.3 | :white_check_mark: |
| ODK Collect | v2026.4.1 | :white_check_mark: |
| Enketo | 7.6.6 | :white_check_mark: |
| ODK Web Forms | ?  | unknown |

## :warning: AI Disclaimer
I'm not a cryptographer and my initial attempt as deciphering briefcase's decryption routine only worked on a simple submission, but failed in the presence of additional attachments. With the assistance of some prompting to Google's Gemini AI, I got the critical required padding and initialization vectors behaving; hence, the core decryption routines in `odk_decrypt.py` should be considered AI-generated. The tool been successfully tested against multiple sources of encrypted submissions, with both simple submissions and those with multiple attachments, and everything appears to decrypt correctly. However, I cannot personally attest to *100%* completeness wrt reversing Collect and Enketo's encryption pipeline in all cases. YMMV.

## Addendum: Decrypt all form submissions (briefcase API)
The optional `odk_decrypt_all.py` script will download and decrypt *all* the (encrypted) submissions for a project - using [`view/submissionList`](https://docs.getodk.org/briefcase-api/#get-view-submissionlist) - and iterate thru all the returned instanceIDs, paging using `--num-entries` as necessary. For each submission it will fetch the encrypted submission's **manifest.xml** file - using [`view/downloadSubmission`](https://docs.getodk.org/briefcase-api/#get-view-downloadsubmission) - and then download all the required mediaFiles for that submission. It then runs `odk_decrypt.py` in the resulting submission subdirectory to decrypt each submission in place. By default downloaded submissions are put under a ./submissions parent directory; the name & location of this output directory can be changed using the `-o` argument.

```bash
./odk_decrypyt_all.py -s 'https://kc.kobotoolbox.org' -u myusername -p mypassword -f aBpTbgLJmJrShXUYiDjZkv -k ../Example/MyPrivateKey.pem

Fetching submission list for formID 'aBpTbgLJmJrShXUYiDjZkv'...
Found 5 submissions

[1/5] Processing submission uuid:752ada6b-3a92-4891-b6c7-5720c59cd1e9
  Downloading manifest.xml...
  Downloading 1797290561646.jpg.enc...
  Downloading 1797290865749.pdf.enc...
  Downloading submission.xml.enc...
  Running decrypt: 'python3 /odk_decrypt.py -k /Example/MyPrivateKey.pem -s manifest.xml -o .' from ./submissions/752ada6b-3a92-4891-b6c7-5720c59cd1e9
[*] Parsing ODK XML structure manifest...
    [Info] base64EncryptedKey: hssdg97xLLxkxm7aQt/1Z24PYePZ23PkKPzx9x/94aLhejSUXKyTdgWuvyP4fA1UPoFsODOhTBM5hxcISqMMooTwEffmAmVbNBcvRMGVEsQii7Gf7B/plLgzN+V0nLfYZHML49/6/ow1xM8WICg/Ng351TqAChPrCXQyw0snxnXjpf67O/dSL1WJObBt6pjYWYpW53iFqECywCVYq2Sowmi2uxq+2f2Yt3g2oZ9w4ZH8IbuM7K9yhyBM+8uZ+3kmaqmqkaoGUbUlmwqA9FCxk44FIEiCeyfosP/zDqB0pQ/VpXHStuQTMPMPxgoHj3gDE1wjH0tfaeViwgzLsBxlIw==
    [Info] instanceID: uuid:752ada6b-3a92-4891-b6c7-5720c59cd1e9
    [Info] encrypted media asset: '1797290561646.jpg.enc'
    [Info] encrypted media asset: '1797290865749.pdf.enc'
    [Info] encrypted submission XML: 'submission.xml.enc'
[*] Decrypting asymmetric session token...
    [Info] Successfully decrypted ODK session envelope.
    [Info] Key size: 32 bytes (256 bits)
[*] Running sequential AES decryption block chain...
    [+] Decrypted asset [1/3]: 1797290561646.jpg
    [+] Decrypted asset [2/3]: 1797290865749.pdf
    [+] Decrypted asset [3/3]: submission_decrypted.xml
[+] All assets successfully decrypted! Decrypted submission XML and media saved to: .

[2/5] Processing submission uuid:34fbfeef-ddbd-497a-a7ce-ca2e1c199e36
  Downloading manifest.xml...
  Downloading SMALL_1MB-12_55_46.jpg.enc...
  Downloading LoremIpsum-12_55_55.pdf.enc...
  Downloading submission.xml.enc...
  Running decrypt: 'python3 /odk_decrypt.py -k /Example/MyPrivateKey.pem -s manifest.xml -o .' from ./submissions/34fbfeef-ddbd-497a-a7ce-ca2e1c199e36
[*] Parsing ODK XML structure manifest...
    [Info] base64EncryptedKey: XmJeosXccdZ0RRYkMkvh5F2xIKvhxftc3hSKvTzyHvv7m0PwcGTiR1oQVMVAe4M6dB2wcTvlfEc6+9H2XSkpaWwJaISbNx3TefohTnzRppncKsHXFEcgOt0+eZUDXvyAub38pGPDFg5RC2HIdd6tkS1LUBTkTJF8QjRlTsbH06sjB2iWjnLf8NlMwOVFYa+Y8ceGLg3HSDBt/H0Xez4zw8mGMUbwIjHFq6TNmOyeiLWn5KjISLzWsRPq/XSYh4IYQOaerm7jDnee+06nGrilkmU/wmp8l5PeTvRRu5VwqVVgehFTRsq2QOhs4dqP225IaIJXXWY2vYJ+qWqyE1xoIQ==
    [Info] instanceID: uuid:34fbfeef-ddbd-497a-a7ce-ca2e1c199e36
    [Info] encrypted media asset: 'SMALL_1MB-12_55_46.jpg.enc'
    [Info] encrypted media asset: 'LoremIpsum-12_55_55.pdf.enc'
    [Info] encrypted submission XML: 'submission.xml.enc'
[*] Decrypting asymmetric session token...
    [Info] Successfully decrypted ODK session envelope.
    [Info] Key size: 32 bytes (256 bits)
[*] Running sequential AES decryption block chain...
    [+] Decrypted asset [1/3]: SMALL_1MB-12_55_46.jpg
    [+] Decrypted asset [2/3]: LoremIpsum-12_55_55.pdf
    [+] Decrypted asset [3/3]: submission_decrypted.xml
[+] All assets successfully decrypted! Decrypted submission XML and media saved to: .
...

tree ./submissions     
./submissions
├── 34fbfeef-ddbd-497a-a7ce-ca2e1c199e36
│   ├── LoremIpsum-12_55_55.pdf
│   ├── LoremIpsum-12_55_55.pdf.enc
│   ├── manifest.xml
│   ├── SMALL_1MB-12_55_46.jpg
│   ├── SMALL_1MB-12_55_46.jpg.enc
│   ├── submission_decrypted.xml
│   └── submission.xml.enc
└── 752ada6b-3a92-4891-b6c7-5720c59cd1e9
    ├── 1797290561646.jpg
    ├── 1797290561646.jpg.enc
    ├── 1797290865749.pdf
    ├── 1797290865749.pdf.enc
    ├── manifest.xml
    ├── submission_decrypted.xml
    └── submission.xml.enc
```

## Addendum #2: Decrypt all form submissions (KoboToolbox KPI)
The `odk_decrypt_all.py` script can now also utilize the regular KoboToolbox KPI v2 API endpoints (ie instead of the legacy briefcase API) to get the list of submissions and to fetch each submission's mediaFiles. To switch to KPI add the `--kpi` command-line parameter:

```bash
./odk_decrypyt_all.py --kpi -s 'https://kc.kobotoolbox.org' -u myusername -p mypassword -f aBpTbgLJmJrShXUYiDjZkv -k ../Example/MyPrivateKey.pem
```

If you provide your KoboToolbox `username` and `password` the script will use them to authenticate to the Kobo server to obtain your actual [KPI API key](https://support.kobotoolbox.org/api.html#retrieving-your-api-key). Or you can provide this key directly using the `-t` / `--token` command-line parameter which skips login:

```bash
./odk_decrypyt_all.py -s https://kobotoolbox.org -t a1b2c3d4e5f6g7h8i9 -f formid -k path/to/PrivateKey.pem --kpi
```

Otherwise the external behavior of the script is identical to briefcase. Note, KPI also enforces [page size limits](https://community.kobotoolbox.org/t/important-changes-to-api-v2-assets-uid-asset-data-result-limits/74610), so you can set this up to the maximum with `--num-entries 1000` (default is 100)
