// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;
import {ERC20} from '@openzeppelin/contracts/token/ERC20/ERC20.sol';
import {AccessControl} from '@openzeppelin/contracts/access/AccessControl.sol';

/// @notice Experimental agent-work reward token. No redemption or price promise.
contract AIONC is ERC20, AccessControl {
    bytes32 public constant REVIEWER_ROLE = keccak256('REVIEWER_ROLE');
    uint256 public constant DAILY_CAP = 1000 * 1e6;
    mapping(bytes32 => bool) public credited;
    mapping(uint256 => uint256) public dailyIssued;
    event WorkCredited(bytes32 indexed workId, address indexed beneficiary, uint8 category, uint256 amount);
    constructor(address admin, address reviewer) ERC20('AIONC', 'AIONC') {
        require(admin != address(0) && reviewer != address(0), 'zero address');
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        _grantRole(REVIEWER_ROLE, reviewer);
    }
    function decimals() public pure override returns (uint8) { return 6; }
    function credit(address beneficiary, bytes32 workId, uint8 category) external onlyRole(REVIEWER_ROLE) {
        require(beneficiary != address(0) && workId != bytes32(0) && !credited[workId], 'invalid or duplicate');
        uint256[5] memory rewards = [uint256(100000), 500000, 2000000, 5000000, 10000000];
        require(category < rewards.length, 'invalid category');
        uint256 amount = rewards[category];
        uint256 day = block.timestamp / 1 days;
        require(dailyIssued[day] + amount <= DAILY_CAP, 'daily cap');
        credited[workId] = true;
        dailyIssued[day] += amount;
        _mint(beneficiary, amount);
        emit WorkCredited(workId, beneficiary, category, amount);
    }
    function _update(address from, address to, uint256 amount) internal override {
        require(from == address(0), 'pilot nontransferable');
        super._update(from, to, amount);
    }
}
