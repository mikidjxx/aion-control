// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;
import {ERC20} from '@openzeppelin/contracts/token/ERC20/ERC20.sol';
import {ERC20Burnable} from '@openzeppelin/contracts/token/ERC20/extensions/ERC20Burnable.sol';

/// @notice Release candidate, not audited. No redemption, price or return is promised, and no share in AION Control.
/// @dev After creation the only way to issue AIONC is to find a proof of work. There is no owner, no pause and no upgrade.
/// Holders can burn AIONC, for example to use it up for a service. Burned units are never issued again.
contract AIONC is ERC20Burnable {
    uint256 public constant MAX_SUPPLY = 1_000_000 * 1e8;
    /// @notice Largest amount that can exist before mining starts.
    uint256 public constant MAX_GENESIS = 100 * 1e8;
    uint256 public constant INITIAL_REWARD = 5 * 1e8;
    /// @notice The reward halves after this many solutions.
    uint256 public constant HALVING = 100_000;
    uint256 public constant TARGET_INTERVAL = 10 minutes;
    uint256 public constant MIN_INTERVAL = 1 minutes;
    /// @notice Easiest target allowed: about 4 million attempts for one solution.
    uint256 public constant EASIEST_TARGET = type(uint256).max >> 22;
    uint256 public constant HARDEST_TARGET = 1 << 32;
    /// @dev One solution moves the difficulty by a sixteenth of its distance from the wanted interval.
    uint256 private constant SMOOTHING = 16;

    bytes32 public challenge;
    uint256 public solutions;
    /// @notice Everything ever issued, burned units included.
    uint256 public issued;
    uint256 public lastSolutionAt;
    uint256 internal _target = EASIEST_TARGET;

    event Genesis(address indexed founder, uint256 amount, bytes32 registryHash);
    event Mined(address indexed miner, uint256 reward, uint256 indexed solution, bytes32 nextChallenge);

    error InvalidGenesis();
    error TooSoon();
    error InvalidProof();
    error MiningFinished();

    /// @param registryUnits AION Control registry total at creation, in minor units.
    /// @param registryHash Fingerprint of the registry rows behind that total.
    constructor(address founder, uint256 registryUnits, bytes32 registryHash) ERC20('AION Control', 'AIONC') {
        if (registryUnits > MAX_GENESIS || registryHash == bytes32(0)) revert InvalidGenesis();
        issued = registryUnits;
        _mint(founder, registryUnits);
        lastSolutionAt = block.timestamp;
        challenge = keccak256(abi.encode(block.chainid, address(this), blockhash(block.number - 1)));
        emit Genesis(founder, registryUnits, registryHash);
    }

    function decimals() public pure override returns (uint8) { return 8; }

    /// @notice Value a proof must not exceed. Doubles for each full day without a solution, so mining cannot get stuck.
    function target() public view returns (uint256) {
        uint256 idleDays = (block.timestamp - lastSolutionAt) / 1 days;
        if (idleDays >= 256 || _target > EASIEST_TARGET >> idleDays) return EASIEST_TARGET;
        return _target << idleDays;
    }

    /// @notice Reward for the next solution.
    function reward() public view returns (uint256) {
        uint256 amount = INITIAL_REWARD >> (solutions / HALVING);
        uint256 left = MAX_SUPPLY - issued;
        return amount < left ? amount : left;
    }

    /// @notice What a miner needs, in one call.
    function work() external view returns (bytes32 currentChallenge, uint256 currentTarget, uint256 opensAt, uint256 currentReward) {
        return (challenge, target(), lastSolutionAt + MIN_INTERVAL, reward());
    }

    function proof(bytes32 forChallenge, address miner, uint256 nonce) public pure returns (uint256) {
        return uint256(keccak256(abi.encode(forChallenge, miner, nonce)));
    }

    /// @notice Pays the reward to `miner`. Anyone may send a proof, but it only ever pays the miner it was made for.
    function mine(address miner, uint256 nonce) external returns (uint256 paid) {
        paid = reward();
        if (paid == 0) revert MiningFinished();
        uint256 elapsed = block.timestamp - lastSolutionAt;
        if (elapsed < MIN_INTERVAL) revert TooSoon();
        uint256 current = target();
        if (proof(challenge, miner, nonce) > current) revert InvalidProof();

        _target = _next(current, elapsed);
        lastSolutionAt = block.timestamp;
        solutions += 1;
        challenge = keccak256(abi.encode(challenge, miner, nonce, blockhash(block.number - 1)));
        issued += paid;
        _mint(miner, paid);
        emit Mined(miner, paid, solutions, challenge);
    }

    function _next(uint256 current, uint256 elapsed) internal pure returns (uint256 next) {
        if (elapsed > 6 * TARGET_INTERVAL) elapsed = 6 * TARGET_INTERVAL;
        // Dividing first is exact enough: current is at least 2**32. The factor is at most 21/16, so this cannot overflow.
        next = current / (SMOOTHING * TARGET_INTERVAL) * ((SMOOTHING - 1) * TARGET_INTERVAL + elapsed);
        if (next > EASIEST_TARGET) return EASIEST_TARGET;
        if (next < HARDEST_TARGET) return HARDEST_TARGET;
    }
}
