# Decentralized-Examination-Platform
Tech stack - Blockchain , IPFS , Django , MySQL 
A decentralized secure examination platform using Django, IPFS, and blockchain to ensure encrypted paper storage, tamper‑proof results, and verifiable academic records. 


Step 1 - Connect Database
Step 2 - Turn on IPFS desktop, Ganache, Remix website file on chrome  [https://remix.ethereum.org/]

Create file name ExamProf.sol and paste it
=============================================================================
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract ExamProof {

    struct Record {
        string cid;
        uint256 timestamp;
    }

    mapping(uint => Record) public records;

    function store(uint id, string memory cid) public {
        records[id] = Record(cid, block.timestamp);
    }

    function get(uint id) public view returns(string memory, uint256){
        Record memory r = records[id];
        return (r.cid, r.timestamp);
    }
}
================================================================================

Step 3 - Compile it 
Step 4 - Go to deploy and run transactions - Change Location to London 
Step 5 - Then click deploy. Copy contract transaction and paste in blockchain.py file.
Step 6 - Run server python manage.py runserver   


====================================================================================

Flow - Storage in IPFS - IPFS CDN stores in Blockchain 