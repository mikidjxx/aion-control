// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;
import "forge-std/Script.sol";
import "../contracts/AIONC.sol";
contract Deploy is Script {
 function run() external returns (AIONC token) {
  require(block.chainid == 84532, "Base Sepolia only");
  address admin = vm.envAddress("AIONC_ADMIN");
  address reviewer = vm.envAddress("AIONC_REVIEWER");
  address founder = vm.envAddress("AIONC_FOUNDER");
  require(admin != reviewer, "separate reviewer");
  vm.startBroadcast();
  token = new AIONC(admin, reviewer, founder);
  vm.stopBroadcast();
  require(token.balanceOf(founder) == 50e6, "genesis mismatch");
 }
}
