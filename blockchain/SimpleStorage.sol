// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract SimpleStorage {
    uint256 private number;

    event NumberSet(uint256 newNumber);

    function setNumber(uint256 _number) public {
        number = _number;
        emit NumberSet(_number);
    }

    function getNumber() public view returns (uint256) {
        return number;
    }
}
