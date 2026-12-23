// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;
import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import "@openzeppelin/contracts/access/Ownable.sol";

contract AIONC is ERC20, Ownable {
    address public immutable beneficiary;
    uint256 public cumulativeIssued;
    event AccrualSettled(uint256 cumulative, uint256 delta);
    constructor(address recipient) ERC20("AION Control", "AIONC") Ownable(recipient) {
        require(block.chainid == 84532, "Base Sepolia only");
        beneficiary = recipient;
        cumulativeIssued = 50 * 10**8;
        _mint(recipient, cumulativeIssued);
    }
    function decimals() public pure override returns (uint8) { return 8; }
    function settle(uint256 cumulativeMinor) external onlyOwner {
        require(cumulativeMinor > cumulativeIssued, "No new accrual");
        uint256 delta = cumulativeMinor - cumulativeIssued;
        cumulativeIssued = cumulativeMinor;
        _mint(beneficiary, delta);
        emit AccrualSettled(cumulativeMinor, delta);
    }
}
