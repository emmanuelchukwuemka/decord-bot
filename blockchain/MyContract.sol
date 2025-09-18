// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract MyContract {
    uint256 public value;
    address public owner;

    event ValueChanged(uint256 newValue, address changedBy);

    modifier onlyOwner() {
        require(msg.sender == owner, "Not owner");
        _;
    }

    constructor() {
        owner = msg.sender;
    }

    function setValue(uint256 _value) public onlyOwner {
        value = _value;
        emit ValueChanged(_value, msg.sender);
    }

    function getValue() public view returns (uint256) {
        return value;
    }
}
