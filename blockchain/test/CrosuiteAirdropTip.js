describe("CrosuiteAirdropTip", function () {
    let CrosuiteAirdropTip;
    let contract;
    let owner;
    let addr1;
    let addr2;
    let token;
    let MockERC20;

    beforeEach(async function () {
        [owner, addr1, addr2] = await ethers.getSigners();
        
        // Deploy mock token
        MockERC20 = await ethers.getContractFactory("MockERC20");
        token = await MockERC20.deploy("Test Token", "TEST", ethers.utils.parseEther("1000"));
        await token.deployed();

        CrosuiteAirdropTip = await ethers.getContractFactory("CrosuiteAirdropTip");
        contract = await CrosuiteAirdropTip.deploy(token.address);
        await contract.deployed();

        // Transfer some tokens to addr1 for testing deposits
        await token.transfer(addr1.address, ethers.utils.parseEther("100"));
    });

    it("Should deploy with correct owner and token", async function () {
        expect(await contract.owner()).to.equal(owner.address);
        expect(await contract.token()).to.equal(token.address);
    });

    it("Should allow deposits", async function () {
        // addr1 deposits tokens
        const depositAmount = ethers.utils.parseEther("10");
        await token.connect(addr1).approve(contract.address, depositAmount);
        await expect(contract.connect(addr1).deposit(depositAmount))
            .to.emit(token, "Transfer")
            .withArgs(addr1.address, contract.address, depositAmount);
    });

    it("Should allow owner to airdrop tokens", async function () {
        // First deposit tokens
        const depositAmount = ethers.utils.parseEther("50");
        await token.connect(addr1).approve(contract.address, depositAmount);
        await contract.connect(addr1).deposit(depositAmount);

        // Then airdrop
        const recipients = [addr1.address, addr2.address];
        const amounts = [ethers.utils.parseEther("10"), ethers.utils.parseEther("15")];
        
        await expect(contract.airdrop(recipients, amounts))
            .to.emit(contract, "AirdropExecuted")
            .withArgs(owner.address, recipients, amounts);
    });

    it("Should only allow owner to execute airdrop", async function () {
        const recipients = [addr1.address];
        const amounts = [ethers.utils.parseEther("10")];
        
        await expect(contract.connect(addr1).airdrop(recipients, amounts))
            .to.be.revertedWith("Not authorized");
    });

    it("Should allow owner to send tips", async function () {
        // First deposit tokens
        const depositAmount = ethers.utils.parseEther("20");
        await token.connect(addr1).approve(contract.address, depositAmount);
        await contract.connect(addr1).deposit(depositAmount);

        // Then send tip
        const tipAmount = ethers.utils.parseEther("5");
        await expect(contract.tip(addr2.address, tipAmount))
            .to.emit(contract, "TipSent")
            .withArgs(owner.address, addr2.address, tipAmount);
    });
});
