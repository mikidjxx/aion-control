// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;
import {ERC20} from '@openzeppelin/contracts/token/ERC20/ERC20.sol';
import {Ownable} from '@openzeppelin/contracts/access/Ownable.sol';
import {Ownable2Step} from '@openzeppelin/contracts/access/Ownable2Step.sol';

/// @notice Release candidate, not audited and not deployed. No redemption, price or return is promised.
/// @dev Mirrors the AION Control registry: 8 decimals, and the total supply equals the last settled registry total.
contract AIONC is ERC20, Ownable2Step {
    uint256 public constant GENESIS = 50 * 1e8;
    /// @notice Supply can never exceed this, whoever owns the contract.
    uint256 public constant MAX_SUPPLY = 1_000_000 * 1e8;
    /// @notice Largest issue in one settlement, and the shortest time between two settlements.
    uint256 public constant MAX_SETTLEMENT = 1_000 * 1e8;
    uint256 public constant SETTLEMENT_INTERVAL = 1 days;

    uint256 public lastSettlementAt;

    event Settled(uint256 cumulative, uint256 delta, bytes32 indexed registryHash);

    error NothingToSettle();
    error SettlementTooLarge();
    error SettlementTooSoon();
    error MaxSupplyExceeded();
    error MissingRegistryHash();

    constructor(address initialOwner) ERC20('AION Control', 'AIONC') Ownable(initialOwner) {
        _mint(initialOwner, GENESIS);
    }

    function decimals() public pure override returns (uint8) { return 8; }

    /// @notice Brings the supply up to the registry total and issues the difference to the owner.
    /// @param cumulative Registry total in minor units, genesis included, not the amount to add.
    /// @param registryHash Fingerprint of the registry rows behind the total, so that anyone holding them can check it.
    function settle(uint256 cumulative, bytes32 registryHash) external onlyOwner {
        uint256 supply = totalSupply();
        if (cumulative <= supply) revert NothingToSettle();
        if (cumulative > MAX_SUPPLY) revert MaxSupplyExceeded();
        uint256 delta = cumulative - supply;
        if (delta > MAX_SETTLEMENT) revert SettlementTooLarge();
        if (registryHash == bytes32(0)) revert MissingRegistryHash();
        if (lastSettlementAt != 0 && block.timestamp < lastSettlementAt + SETTLEMENT_INTERVAL) revert SettlementTooSoon();
        lastSettlementAt = block.timestamp;
        _mint(owner(), delta);
        emit Settled(cumulative, delta, registryHash);
    }
}
