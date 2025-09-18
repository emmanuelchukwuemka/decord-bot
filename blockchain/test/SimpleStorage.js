describe("SimpleStorage", function () {
    it("Should store and retrieve the correct number", async function () {
        const SimpleStorage = await ethers.getContractFactory("SimpleStorage");
        const storage = await SimpleStorage.deploy();
        await storage.deployed();

        await storage.setNumber(42);
        const result = await storage.getNumber();
        expect(result.toString()).to.equal("42");
    });
});
