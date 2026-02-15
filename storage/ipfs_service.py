import ipfshttpclient
import os
import shutil
import warnings

# optional: silence version warning
warnings.filterwarnings("ignore", category=UserWarning)


class IPFSService:
    def __init__(self):
        # connect to local IPFS node
        self.client = ipfshttpclient.connect("/ip4/127.0.0.1/tcp/5001")

    def upload_file(self, file_path):
        """
        Upload file to IPFS and return CID
        """
        try:
            res = self.client.add(file_path)
            return res["Hash"]
        except Exception as e:
            print("IPFS Upload Error:", e)
            return None

    def download_file(self, cid, output_path):
        """
        Download file from IPFS and place actual file at output_path
        (handles IPFS folder behavior on Windows)
        """
        try:
            temp_dir = output_path + "_dir"

            # download (IPFS creates a directory)
            self.client.get(cid, target=temp_dir)

            # find the actual file inside downloaded folder
            for root, dirs, files in os.walk(temp_dir):
                if files:
                    actual_file = os.path.join(root, files[0])
                    shutil.move(actual_file, output_path)
                    break

            # cleanup temp directory
            shutil.rmtree(temp_dir, ignore_errors=True)

            return True

        except Exception as e:
            print("IPFS Download Error:", e)
            return False
