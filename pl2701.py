"""_Python implementation of PL2701, PL2751, PL27A1 bulk interfaces_

    These chipsets are found in USB 'host-to-host' communication cables. This implementation has been written using information from the PL2701 SDK : https://github.com/ProlificCom/PL2701_Libusb_SDK

    Classes defined:
        PL2701 - to use with PL2701 chipset
        PL2751 - to use with PL2751 chipset
        PL27A1 - to use with PL27A1 chipset

    Main methods:
        `read()`  - read data sent by remote endpoint
        `write()` - write data to remote endpoint
        `get_status_str()` - gets current status of the local and remote endpoint, as string.
        `is_[local|remote]_[attached|superspeed|suspend]` - gets the corresponding status bit as boolean.

    Example use:
    ```
    from pl2701 import PL27A1
    my_device = PL27A1()
    while not my_device.is_remote_attached():
        time.sleep(1)

    my_device.write(b'Hello')
    print(my_device.read().decode('ascii', errors='replace'))
    ````
"""

import usb.core
from ctypes import Structure, c_uint16
from functools import cached_property

# default values for VID and PID
PROLIFIC_VID    = 0x067B
PL2701_PID      = 0x2701
PL25A1_PID      = 0x25A1
PL27A1_PID      = 0x27A1

# Endpoints for Inteface 5
BULK_INTERFACE5_EP1_OUT_ADDR   = 0x08   # Bulk endpoint 1 Out Address
BULK_INTERFACE5_EP1_IN_ADDR    = 0x89   # Bulk endpoint 1 In Address
BULK_EP1_FIFO_SIZE             = 2048

class PL27xx_STATUS(Structure):
    """_Bit-field defined structure of 2 bytes, used to interpret data returned by the `GET STATE` control request._
    """
    _fields_ = [
		( 'pad',            c_uint16, 1),
	    ( 'localAttached',  c_uint16, 1),   # Local device was attached when it's 1
	    ( 'localSpeed',     c_uint16, 1),   # Local device is running at super speed (USB 3.0) when it's 1 
	    ( 'localSuspend',   c_uint16, 1),   # Local device was suspend when it's 1
	    ( 'pad1',           c_uint16, 5),
	    ( 'remoteAttached', c_uint16, 1),   # Remote device was attached when it's 1
	    ( 'remoteSpeed',    c_uint16, 1),   # Remote device is running at super speed (USB 3.0) when it's 1 
	    ( 'remoteSuspend',  c_uint16, 1),   # Remote device was suspend when it's 1
	    ( 'pad2',           c_uint16, 4)
    ]

class PL27xx:
    """_Generic PL27xxx class for interfacing with PL27xxx Prolific USB host-to-host chip_

        Should be compatible with Prolific PL2701, PL25A1, PL27A1.
    """
    def __init__(self, vid:int=PROLIFIC_VID, pid:int=PL2701_PID , bus:int|None=None, address:int|None=None):
        """_initialises the instance according to the provided arguments_

        The USB device will be searched on the bus according to the given arguments.
        If no device is found, a ValueError exception is raised.

        Args:
            vid (int, optional): _idVendor_. Defaults to 0x067B, corresponding to Prolific.
            pid (int, optional): _idProduct_. Defaults to 0x2701, the PL2701 chip.
            bus (int | None, optional): _bus number where the device is attached. Useful if multiple devices are attached_. Defaults to None.
            address (int | None, optional): _address of the device on the bus. Useful if multiple devices are attached_. Defaults to None.

            If multiple devices match the given arguments, the first found is used. Use *lsusb* to find the bus and device address to specify as arguments.

        Raises:
            ValueError: _No device mathcing the given arguments has been found_
        """
        self._device: usb.core.Device = self._find(vid=vid, pid=pid, bus=bus, address=address) # type:ignore
        self._status: PL27xx_STATUS   = None # type:ignore

    @cached_property
    def output(self):
        """_Bulk endpoint 1 OUT_"""
        return self._find_endpoint(BULK_INTERFACE5_EP1_OUT_ADDR)

    @cached_property
    def input(self):
        """_Bulk endpoint 1 IN_"""
        return self._find_endpoint(BULK_INTERFACE5_EP1_IN_ADDR)

    @cached_property
    def interface(self):
        """_USB interface for the active configuration_"""

        cfg:usb.core.Configuration = self._device.get_active_configuration() # type: ignore
        return cfg[(0,0)]

    def get_status(self) -> PL27xx_STATUS:
        """_issues a GET STATE control request, and returns a PL27xx_STATUS Structure containing the answer_

        See:
            is_local_attached, is_local_superspeed, is_local_suspend,
            is_remote_attached, is_remote_superpseed, is_remote_suspend
        """
        # GET STATE:: C0 F1, expect 2 bytes in return.
        self._status = PL27xx_STATUS.from_buffer_copy(self._device.ctrl_transfer(0xC0,0xF1, data_or_wLength=2))
        return self._status

    def is_local_attached(self) -> bool:
        """_returns _True_ if local device is attached_"""
        return bool(self.get_status().localAttached)
    def is_local_superspeed(self) -> bool:
        """_returns _True_ if local device is running at super speed (USB 3.0)_"""
        return bool(self.get_status().localSpeed)
    def is_local_suspend(self) -> bool:
        """_returns _True_ if local device is suspend_"""
        return bool(self.get_status().localSuspend)

    def is_remote_attached(self) -> bool:
        """_returns _True_ if remote device is attached_"""
        return bool(self.get_status().remoteAttached)
    def is_remote_superspeed(self) -> bool:
        """_returns _True_ if remote device is running at super speed (USB 3.0)_"""
        return bool(self.get_status().remoteSpeed)
    def is_remote_suspend(self) -> bool:
        """_returns _True_ if remote device is suspend_"""
        return bool(self.get_status().remoteSuspend)

    def get_status_str(self):
        self.get_status()
        return "Local device status: {}, {}, {}".format(\
                "Suspend" if self._status.localSuspend else "Active",
			    "Attached" if self._status.localAttached else "Unplug",
                "Super speed" if self._status.localSpeed else "High speed") +\
                "\n" + \
                "Remote device status: {}, {}, {}".format(\
                "Suspend" if self._status.remoteSuspend else "Active",
			    "Attached" if self._status.remoteAttached else "Unplug",
                "Super speed" if self._status.remoteSpeed else "High speed"
                )

    def _find_endpoint(self, address) -> usb.core.Endpoint :
        # find sender descriptor
        endpoint = usb.util.find_descriptor(
            self.interface,
            # match output endpoint
            custom_match = lambda e: \
                e.bEndpointAddress == address
            ) #type: ignore
        if endpoint is None:
            raise ValueError('Could not find endpoint with bEndpointAddress=0xf{address:02x}')
        return endpoint # type:ignore

    def write(self, data, timeout=None):
        """_sends data to remote endpoint_

        Args:
            data : _buffer to send_
            timeout (optional): _timeout in milliseconds_

        Returns:
            _Number of bytes written_

        Raises:
            usb.core.USBTimeoutError: _time out while writing data_

        For details, see usb.core.Device.write()
        """
        return self.output.write(data, timeout)

    def read(self, size_or_buffer=BULK_EP1_FIFO_SIZE, timeout=None):
        """_receives data from remote endpoint_

        Args:
            size_or_buffer (optional): _Either the number of bytes to read or an array object where the data will be put. Defaults to 2048: will read at most 2048 bytes and returns the read data_
            timeout (optional): _Time limit of the operation in milliseconds_

        Returns:
            _Either an array object or the number of bytes read._

        Raises:
            usb.core.USBTimeoutError: _time out while reading data_

        For details, see usb.core.Device.read()
        """
        return self.input.read(size_or_buffer,timeout)

    def _find(self, vid:int, pid:int, bus:int|None=None, address:int|None=None):
        """_Finds a USB device on the bus._

            Args:
                vid (int): _idVendor_
                pid (int): _idProduct_
                bus (int | None, optional): _Bus number_. Defaults to None.
                address (int | None, optional): _Device addess on bus_. Defaults to None.

            Raises:
                ValueError: _if no device has been found_

            Returns:
                usb.core.Device: _the first device found matching the given parameters_
        """

        find_args={'idVendor': vid, 'idProduct' : pid}

        for name in ('bus', 'address'):
            if locals()[name] is not None:
                find_args[name]=locals()[name]

        dev = usb.core.find(**find_args) #type: ignore

        if dev is None:
            raise ValueError('USB Device not found')

        return dev

    def __repr__(self):
        return f'{self.__class__.__mro__[0]}, {repr(self._device)}'

    def __str__(self):
        return str(self._device)

class PL2701(PL27xx):
    """PL2701 device."""
    def __init__(self, **kwargs) -> None:
        super().__init__(pid=PL2701_PID, **kwargs)

class PL5A1(PL27xx):
    """PL25A1 device. (https://prolificusa.com/product/pl25a1-hi-speed-usb-host-host-bridge-controller/)"""
    def __init__(self, **kwargs) -> None:
        super().__init__(pid=PL25A1_PID, **kwargs)

class PL27A1(PL27xx):
    """PL27A1 device. (https://prolificusa.com/product/pl27a1-super-speed-usb-host-host-bridge-controller/)"""
    def __init__(self, **kwargs) -> None:
        super().__init__(pid=PL27A1_PID, **kwargs)