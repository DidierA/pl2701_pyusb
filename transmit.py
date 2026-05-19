from pl2701 import PL27xx

import time
from hexdump import hexdump
from itertools import cycle
import argparse
from argparse import Namespace
from usb.core import USBTimeoutError

# default values for VID and PID
PROLIFIC_VID    = 0x067B
PL27A1_PID      = 0x27A1

# values taken from PL2701 SDK, in pl2701.h
BULK_USB3_TIMEOUT   = 1000   # Bulk transfer Timeout in millisecond
SLEEP_TIME          =  500   # Default sleep time in millisecond

DATA_TRANSFER_SIZE  = 512    # 512 bytes for each transfer round
TRANSFER_ROUND_NO   = 10     # The number of rounds sender will

def parse_arguments() -> Namespace:

    def string_to_int(s: str) -> int:
        """ _interpret_ s _as an interger, as python interpreter does.  
            Allows use of 0x notation in parameters expecting int._
        """
        return int(s,0)

    parser=argparse.ArgumentParser(description='Prolific python poc - send or receive data through PL27xx cable',
                                   epilog="You can find vid,pid,bus and address by runing 'lsusb'")
    parser.add_argument('--vid', type=string_to_int, default=PROLIFIC_VID, help='idVendor (default: 0x%(default)04x)')
    parser.add_argument('--pid', type=string_to_int, default=PL27A1_PID, help='idProduct (default: 0x%(default)04x)')
    parser.add_argument('--bus', type=string_to_int, help='Bus number')
    parser.add_argument('--address', type=string_to_int, help='Device address on bus')
    parser.add_argument('role', choices=['send','recv'], help='Role')
    return parser.parse_args()

def recv(dev: PL27xx) -> None :
    """_Receives blocks of max_ DATA_TRANSFER_SIZE _bytes.
    Prints hex dump of each received data block._

    Args:
        dev (PL27xx): _USB device to use_
    """

    print("Flush Endpoint IN FIFO first")
    try:
        data=dev.read(timeout=BULK_USB3_TIMEOUT)
    except USBTimeoutError:
        pass

    print("Start to receive the data")
    while True:
        try:
            data=dev.read(timeout=BULK_USB3_TIMEOUT)
            print(f'\nRead {len(data)} bytes:')
            print(hexdump(data))

        except USBTimeoutError:
            pass

def send(dev: PL27xx) -> None:
    """_Sends_ TRANSFER_ROUND_NO _blocks of_ DATA_TRANSFER_SIZE. _Waits_ SLEEP_TIME _after each block._

    Args:
        dev (PL27xx): _USB interface to use_
    """

    feeder=cycle(range(256))
    send_data=bytes([next(feeder) for _ in range(DATA_TRANSFER_SIZE)])

    print("Start to send the data")

    for _ in range(TRANSFER_ROUND_NO):
        sent_bytes=dev.write(send_data,timeout=BULK_USB3_TIMEOUT)
        print(f'Sent {sent_bytes}bytes to the receiver')
        time.sleep(SLEEP_TIME / 1000.0)

def main() -> None:
    args=parse_arguments()
    dev = PL27xx(vid=args.vid, pid=args.pid, bus=args.bus, address=args.address)

    # wait for remote to be ready
    while True:
        print(dev.get_status_str())
        if dev.is_remote_attached():
            break
        time.sleep(SLEEP_TIME / 1000.0)

    match args.role:
        case 'recv':
            recv(dev)
        case 'send':
            send(dev)

if __name__ == "__main__":
    main()