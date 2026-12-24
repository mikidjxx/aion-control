// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;
import "forge-std/Script.sol";
import "../contracts/AIONC.sol";

/// @dev Test networks only: Base Sepolia (84532) and a local chain (31337). A real network needs its own reviewed change.
contract Deploy is Script {
    function run() external returns (AIONC token) {
        require(block.chainid == 84532 || block.chainid == 31337, "test networks only");
        address owner = vm.envAddress("AIONC_OWNER");
        vm.startBroadcast();
        token = new AIONC(owner);
        vm.stopBroadcast();
        require(token.totalSupply() == token.GENESIS() && token.balanceOf(owner) == token.GENESIS(), "genesis mismatch");
    }
}
