async function main() {
    const [deployer] = await ethers.getSigners();
    console.log("Deploying contracts with the account:", deployer.address);

    // Deploy MyContract
    const MyContract = await ethers.getContractFactory("MyContract");
    const myContract = await MyContract.deploy();
    await myContract.deployed();

    console.log("MyContract deployed to:", myContract.address);
    console.log("Initial value:", await myContract.value());

    // Deploy SimpleStorage
    const SimpleStorage = await ethers.getContractFactory("SimpleStorage");
    const simpleStorage = await SimpleStorage.deploy();
    await simpleStorage.deployed();

    console.log("SimpleStorage deployed to:", simpleStorage.address);
    console.log("Initial number:", await simpleStorage.getNumber());

    // Deploy MockERC20 (for testing CrosuiteAirdropTip)
    const MockERC20 = await ethers.getContractFactory("MockERC20");
    const mockERC20 = await MockERC20.deploy("Test Token", "TEST", ethers.utils.parseEther("1000"));
    await mockERC20.deployed();

    console.log("MockERC20 deployed to:", mockERC20.address);
    console.log("Total supply:", ethers.utils.formatEther(await mockERC20.totalSupply()));

    // Deploy CrosuiteAirdropTip
    const CrosuiteAirdropTip = await ethers.getContractFactory("CrosuiteAirdropTip");
    const crosuiteAirdropTip = await CrosuiteAirdropTip.deploy(mockERC20.address);
    await crosuiteAirdropTip.deployed();

    console.log("CrosuiteAirdropTip deployed to:", crosuiteAirdropTip.address);
    console.log("CrosuiteAirdropTip token:", await crosuiteAirdropTip.token());
    
    // Show new features
    const feeRate = await crosuiteAirdropTip.airdropFeeRate();
    const feeRecipient = await crosuiteAirdropTip.feeRecipient();
    console.log("\n🆕 Enhanced Airdrop Features:");
    console.log("- Automatic token collection with fees");
    console.log("- On-chain campaign management");
    console.log("- Current fee rate:", feeRate.toString(), "basis points (" + (feeRate / 100) + "%)");
    console.log("- Fee recipient:", feeRecipient);
    console.log("- Campaign tracking and eligibility checking");

    // Export addresses to a file for the bot to use
    const addresses = {
        MyContract: myContract.address,
        SimpleStorage: simpleStorage.address,
        MockERC20: mockERC20.address,
        CrosuiteAirdropTip: crosuiteAirdropTip.address
    };

    // Use dynamic import for fs in ES module
    const fs = await import('fs');
    fs.writeFileSync('deployed-addresses.json', JSON.stringify(addresses, null, 2));
    console.log("Addresses saved to deployed-addresses.json");
}

main().catch((error) => {
    console.error(error);
    process.exitCode = 1;
});
