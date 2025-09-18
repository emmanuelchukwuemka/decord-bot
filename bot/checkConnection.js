import { ethers } from "ethers";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

// Re-create __dirname in ESM
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Load contract ABI
const abiPath = path.join(__dirname, "../artifacts/contracts/MyContract.sol/MyContract.json");
const contractJson = JSON.parse(fs.readFileSync(abiPath, "utf8"));
const abi = contractJson.abi;

// Load deployed addresses
const addressesPath = path.join(__dirname, "../deployed-addresses.json");
const addresses = JSON.parse(fs.readFileSync(addressesPath, "utf8"));
const contractAddress = addresses.MyContract;

// Connect to Hardhat node
const provider = new ethers.providers.JsonRpcProvider("http://127.0.0.1:8545");

async function main() {
    // Get accounts from Hardhat local node
    const accounts = await provider.listAccounts();
    const signer = await provider.getSigner(accounts[0]);

    const contract = new ethers.Contract(contractAddress, abi, signer);

    // Example: call contract function
    const value = await contract.getValue();
    console.log("✅ Connected! Contract value is:", value.toString());
}

main().catch(console.error);
