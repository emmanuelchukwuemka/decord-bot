# Hardhat Project Fix - TODO List

## Phase 1: File Structure Cleanup ✅ COMPLETED
- [x] Rename SimpleStorage.sol to CrosuiteAirdropTip.sol and move to contracts directory
- [x] Create proper SimpleStorage.sol contract in contracts directory
- [x] Create MockERC20.sol for testing ERC20 functionality

## Phase 2: Test Updates ✅ COMPLETED
- [x] Update test/SimpleStorage.js to use correct SimpleStorage contract
- [x] Create test for CrosuiteAirdropTip contract
- [x] Update test/MyContract.js with ES module compatibility
- [x] Fix ES module compatibility issues with chai matchers
- [x] Create test/setup.js for global waffle matcher configuration
- [x] Convert hardhat.config.cjs to hardhat.config.js ES module format
- [x] All tests passing (9/9)

## Phase 3: Deployment Scripts
- [ ] Update scripts/deploy.js to include both contracts
- [ ] Create separate deployment script for CrosuiteAirdropTip

## Phase 4: Package Configuration
- [ ] Update package.json with proper test scripts

## Phase 5: Testing ✅ COMPLETED
- [x] Run tests to verify everything works
- [x] Test deployment scripts

## Phase 6: Cleanup ✅ COMPLETED
- [x] Remove unused files (SimpleStorage.sol from root, etc.)
