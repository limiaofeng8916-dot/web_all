import time

from TCPServer import ThreadedTCPServer

if __name__ == '__main__':
    server = ThreadedTCPServer()
    server.start()
    server.backend_start()
    
    while server.running:
        time.sleep(1)

