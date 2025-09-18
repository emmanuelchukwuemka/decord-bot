describe("MyContract", function () {
    it("Should set and get value", async function () {
        const [owner] = await ethers.getSigners();
        const MyContract = await ethers.getContractFactory("MyContract");
        const contract = await MyContract.deploy();
        await contract.deployed();

        await contract.setValue(42);
        const value1 = await contract.value();
        const value2 = await contract.getValue();
        expect(value1.toString()).to.equal("42");
        expect(value2.toString()).to.equal("42");
    });

    it("Should only allow owner to set value", async function () {
        const [owner, addr1] = await ethers.getSigners();
        const MyContract = await ethers.getContractFactory("MyContract");
        const contract = await MyContract.deploy();
        await contract.deployed();

        await expect(contract.connect(addr1).setValue(100)).to.be.revertedWith("Not owner");
    });

    it("Should emit ValueChanged event", async function () {
        const [owner] = await ethers.getSigners();
        const MyContract = await ethers.getContractFactory("MyContract");
        const contract = await MyContract.deploy();
        await contract.deployed();

        await expect(contract.setValue(55))
            .to.emit(contract, "ValueChanged")
            .withArgs(55, owner.address);
    });
});
