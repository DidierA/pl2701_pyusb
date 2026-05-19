# Python implementation of PL2701 SDK
This module implements the functionality of [PL2701_Libusb_SDK](https://github.com/ProlificCom/PL2701_Libusb_SDK) in python, using [pyUSB](https://github.com/pyusb/pyusb)

## Goal
This allows bulk data transfer using USB 'Host-to-host' cables based on Prolific chips (ususaly called 'Windows USB Easy Transfer cable'). It has been tested with PL27A1, should be compatible with PL2701 and PL2751. The end goal is to write an application compatible with Prolific's PClinq application, which is only available on Windows and macOS, but this requires understanding the underlying protocol.

## Requirements
 - [pyusb](https://github.com/pyusb/pyusb)

## Example
Please see `transmit.py` source code for an implementation example. This program reproduces the functionality of PL2701_Libusb_SDK's `transmit.cpp`, with added options to select which USB device to use in case multiple matching devices are found.

### With two hosts
You can follow the same instructions as for the [original repo](https://github.com/ProlificCom/PL2701_Libusb_SDK/blob/master/Source/Readme.txt):

1. Connect both sides of cable to two PCs running linux. One is called A, the other is called B.
2. on A, execute the following command
```
sudo python ./transmit.py recv
```
3. on B, execute the following command
```
sudo python ./transmit.py send
```

Data is sent from the sender to the receiver, which dumps the data received on screen.

### On a single host, using two USB ports
1. Connect both sides of the cable to the same host. Each 'end' of the cable is seen as one USB device.
2. use `lsusb -d 067b:` to list Prolific devices. You should see two devices. In the below example the chipset used is PL27A1
```
Bus 002 Device 007: ID 067b:27a1 Prolific Technology, Inc. USB-To-USB Cable Bridge
Bus 002 Device 008: ID 067b:27a1 Prolific Technology, Inc. USB-To-USB Cable Bridge
```
3. Take note of the bus and address of both devices. In our example the first device is at bus 2, address 7, and the other at bus 2, address 8.
4. execute the following command, changing the arguments to match your first device:
```
sudo python ./transmit.py --bus 2 --address 7 recv
```
5. in another terminal, execute the following command, changing the arguments to match your second device:
```
sudo python ./transmit.py --bus 2 --address 8 send
```

Data is sent from the sender to the receiver, which dumps the data received on screen.