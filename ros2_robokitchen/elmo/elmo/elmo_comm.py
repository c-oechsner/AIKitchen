#! /usr/bin/env python3
import socket
import re
import time

import rclpy
from rclpy.logging import get_logger
from elmo.elmo_helper import ElmoCommError

logger = get_logger('ElmoComm')


class ElmoComm:
    def __init__(self, ip: str, port: int, wait_timeout_s=5):
        self.ip = ip
        self.port = port
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        #self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.setblocking(True)
        self.sock.settimeout(wait_timeout_s)
        
    def send(self, cmd: str):
        if not isinstance(cmd, str):
            logger.error(f"Command must be a string, got {type(cmd)}: {cmd}")
            return False, None
                    
        logger.debug(f"Sending command: {cmd} to {self.ip}:{self.port}")

        if not cmd.endswith('\r'):
            cmd += '\r'

        self.sock.sendto(cmd.encode(), (self.ip, self.port))

        complete_message = b''
        try:
            while True:
            #while not re.match(r'^.*(\r)+.*\??;$', complete_message):
                data, address = self.sock.recvfrom(4096)
                logger.debug(f'received {data}')
                complete_message += data
                if complete_message[-1] == ord(';'):
                    break

        except socket.timeout:
            logger.error(f"Timeout while waiting for response from {self.ip}. Command: {cmd}")
            time.sleep(1)
            return False, None
        except socket.error as e:
            logger.error(f"Socket error: {e} while sending command '{cmd}' to {self.ip}, {e.errno}.")
            if e.errno == socket.errno.EAGAIN:
                logger.error(f"Socket error: {e}. No data received from {self.ip}.")
                return False, None
            else:
                logger.error(f"Socket error: {e}.")
                return False, None
            
        time.sleep(0.05)
        return self.analyse_elmo_answer(complete_message)

    def analyse_elmo_answer(self, data: bytes):
        received = data.split(b'\r')
        try:
            received = [b for b in received if b.decode("utf-8")]
        except Exception:
            logger.error(f"Error decoding data: {received}")
            return False, None

        if len(received) == 2:
            orig, res = received
            res, rem = res.split(b';')  # remove semicolon
            succ = res.decode()[-1] != '?' if len(res.decode()) > 0 else True
        elif len(received) == 1 or not rem == '':
            logger.warn(f"Received unusual data: {data}")
            succ, res = True, received[0]
        else:
            logger.error(f"Received no data: {data}")
            succ, res = False, b''

        if len(res.decode()) > 0 and res.decode()[-1] == '?':
            _, err_code = self.send('EC')
            try:                
                logger.error(f"Command {orig} failed with error {ElmoCommError(int(err_code)).name}")
            except:
                logger.error(f"Command {orig} failed with error code {err_code}. Refer to the manual.")

        return succ, res.decode(errors='replace')

if __name__ == '__main__':
    rclpy.init()
    elmo_comm = ElmoComm('10.163.18.230', 5001)
    inp = "Enter command: "
    while inp != '':
        inp = input("Enter command: ")
        print(elmo_comm.send(inp))

