import "@nomiclabs/hardhat-waffle";

/** @type import('hardhat/config').HardhatUserConfig */
export default {
  solidity: "0.8.20",
  networks: {
    hardhat: {},
  },
  mocha: {
    require: ["test/setup.js"]
  }
};
