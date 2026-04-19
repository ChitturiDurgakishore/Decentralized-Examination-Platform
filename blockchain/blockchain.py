from web3 import Web3
import json
from pathlib import Path

GANACHE_URL = "http://127.0.0.1:7545"
CONTRACT_ADDRESS = "0x5B38Da6a701c568545dCfcB03FcB875f56beddC4"

# connect to ganache
w3 = Web3(Web3.HTTPProvider(GANACHE_URL))

# load abi file
BASE_DIR = Path(__file__).resolve().parent
abi_path = BASE_DIR / "abi.json"

with open(abi_path) as f:
    abi = json.load(f)

contract = w3.eth.contract(address=CONTRACT_ADDRESS, abi=abi)
account = w3.eth.accounts[0]


def store_on_chain(record_id, cid):
    tx = contract.functions.store(record_id, cid).transact({
        "from": account
    })
    receipt = w3.eth.wait_for_transaction_receipt(tx)
    return receipt.transactionHash.hex()
