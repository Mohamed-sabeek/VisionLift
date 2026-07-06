"""
Virtual Elevator State Engine for VisionLift Backend.
Simulates the physical behavior of a smart elevator, maintaining single-source-of-truth state.
"""

import asyncio
import logging
import queue
import collections
from enum import Enum
from typing import List, Optional, Deque
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class Direction(str, Enum):
    UP = "UP"
    DOWN = "DOWN"
    IDLE = "IDLE"


class DoorState(str, Enum):
    OPEN = "OPEN"
    OPENING = "OPENING"
    CLOSING = "CLOSING"
    CLOSED = "CLOSED"


class ElevatorState(str, Enum):
    IDLE = "IDLE"
    DOOR_CLOSING = "DOOR_CLOSING"
    MOVING = "MOVING"
    ARRIVING = "ARRIVING"
    DOOR_OPENING = "DOOR_OPENING"
    WAITING = "WAITING"


class ElevatorService:
    """Core simulation engine for the elevator hardware."""
    
    def __init__(self, websocket: WebSocket):
        self.websocket = websocket
        
        # Timing Configuration
        self.floor_time = 1.0       # Seconds per floor travel
        self.door_opening_time = 2.0
        self.door_open_time = 3.0
        self.door_closing_time = 2.0
        
        # Core State
        self.current_floor = 0
        self.target_floor: Optional[int] = None
        self.direction = Direction.IDLE
        self.moving = False
        self.door = DoorState.CLOSED
        self.state = ElevatorState.IDLE
        
        # Queues
        self.command_inbox = queue.Queue()  # Thread-safe for external services
        self.floor_queue: Deque[int] = collections.deque()
        
        # Telemetry
        self.progress = 0
        self.eta = 0
        
        # Concurrency
        self.task: Optional[asyncio.Task] = None

    def start(self):
        """Starts the asynchronous Elevator Engine loop."""
        if not self.task:
            self.task = asyncio.create_task(self._run_engine())
            logger.info("Elevator State Engine Started for a session")

    def stop(self):
        """Stops the Elevator Engine."""
        if self.task:
            self.task.cancel()
            self.task = None
            logger.info("Elevator State Engine Stopped for a session")
            
    async def add_request(self, command: str):
        """Processes commands immediately, bypassing the inbox delay."""
        if command.startswith("FLOOR_"):
            floor_str = command.split("_")[1]
            floor = 0 if floor_str == "G" else int(floor_str)
            self.enqueue(floor)
            
        elif command == "OPEN_DOOR":
            if self.moving:
                logger.warning("Rejected: Cannot open door while moving")
                return
            if self.door in [DoorState.OPEN, DoorState.OPENING]:
                logger.warning("Rejected: Door already open or opening")
                return
                
            if self.state in [ElevatorState.IDLE, ElevatorState.WAITING]:
                self.state = ElevatorState.DOOR_OPENING
            logger.info("Command Accepted: OPEN_DOOR")
            await self.broadcast_state()
            
        elif command == "CLOSE_DOOR":
            if self.door in [DoorState.CLOSED, DoorState.CLOSING]:
                logger.warning("Rejected: Door already closed or closing")
                return
                
            if self.state == ElevatorState.WAITING:
                self.state = ElevatorState.DOOR_CLOSING
            logger.info("Command Accepted: CLOSE_DOOR")
            await self.broadcast_state()

    def enqueue(self, floor: int) -> None:
        """Adds a floor to the queue if valid."""
        if floor == self.current_floor and self.state == ElevatorState.IDLE:
            return
        if floor in self.floor_queue:
            return
        
        self.floor_queue.append(floor)
        logger.info(f"Request Added\nFloor {floor}\nQueue\n{list(self.floor_queue)}")
        self._trigger_queue_update()

    def dequeue(self) -> Optional[int]:
        """Removes and returns the completed request."""
        if self.is_empty():
            return None
        floor = self.floor_queue.popleft()
        self._trigger_queue_update()
        return floor

    def peek(self) -> Optional[int]:
        """Returns the next request without removing it."""
        if self.is_empty():
            return None
        return self.floor_queue[0]

    def is_empty(self) -> bool:
        """Checks if the queue is empty."""
        return len(self.floor_queue) == 0

    def _trigger_queue_update(self) -> None:
        """Helper to safely trigger an async broadcast of the queue."""
        if self.task:
            asyncio.create_task(self.broadcast_queue())

    async def _process_inbox(self):
        pass

    async def _run_engine(self):
        """Main asynchronous simulation loop."""
        while True:
            try:
                await self.execute_command()
                await self.broadcast_state()
                await asyncio.sleep(0.1)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Elevator Engine Error: {e}")
                await asyncio.sleep(1)

    async def execute_command(self):
        """Executes the state machine logic for the elevator."""
        if self.state == ElevatorState.IDLE:
            if not self.is_empty():
                self.target_floor = self.peek()
                if self.door != DoorState.CLOSED:
                    self.state = ElevatorState.DOOR_CLOSING
                else:
                    self.state = ElevatorState.MOVING
                    self.moving = True
                    self._set_direction()
                    logger.info(f"Moving to Floor {self.target_floor}")
        
        elif self.state == ElevatorState.DOOR_CLOSING:
            self.door = DoorState.CLOSING
            logger.info("Door Closing")
            await self.broadcast_state()
            
            timer = 0.0
            while timer < self.door_closing_time and self.state == ElevatorState.DOOR_CLOSING:
                await asyncio.sleep(0.1)
                timer += 0.1
                
            self.door = DoorState.CLOSED
            
            if not self.is_empty():
                self.target_floor = self.peek()
                self.state = ElevatorState.MOVING
                self.moving = True
                self._set_direction()
                logger.info(f"Moving to Floor {self.target_floor}")
            else:
                self.target_floor = None
                self.state = ElevatorState.IDLE
                
        elif self.state == ElevatorState.DOOR_OPENING:
            self.door = DoorState.OPENING
            logger.info("Door Opening")
            await self.broadcast_state()
            
            timer = 0.0
            while timer < self.door_opening_time and self.state == ElevatorState.DOOR_OPENING:
                await asyncio.sleep(0.1)
                timer += 0.1
                
            self.door = DoorState.OPEN
            self.state = ElevatorState.WAITING
            logger.info("Door Open. Ready")
            
        elif self.state == ElevatorState.WAITING:
            # Keep door open for a duration, but close immediately if a floor is requested
            timer = 0.0
            while timer < self.door_open_time and self.state == ElevatorState.WAITING and self.is_empty():
                await asyncio.sleep(0.1)
                timer += 0.1
                
            if self.state == ElevatorState.WAITING:
                self.state = ElevatorState.DOOR_CLOSING
                
        elif self.state == ElevatorState.MOVING:
            if self.target_floor is None:
                self.state = ElevatorState.IDLE
                self.moving = False
                return
                
            if self.current_floor == self.target_floor:
                logger.info(f"Arrived Floor {self.current_floor}")
                self.state = ElevatorState.ARRIVING
                self.moving = False
                self.direction = Direction.IDLE
            else:
                logger.info(f"Moving {self.direction.value}")
                self.eta = abs(self.target_floor - self.current_floor) * self.floor_time
                
                timer = 0.0
                while timer < self.floor_time and self.state == ElevatorState.MOVING:
                    await asyncio.sleep(0.1)
                    timer += 0.1
                
                if self.direction == Direction.UP:
                    self.current_floor += 1
                elif self.direction == Direction.DOWN:
                    self.current_floor -= 1
                    
                logger.info(f"Passing Floor {self.current_floor}")
                # Emit floor update separately as requested
                try:
                    await self.websocket.send_json({
                        "type": "floor_update",
                        "current_floor": self.current_floor
                    })
                except Exception:
                    pass

        elif self.state == ElevatorState.ARRIVING:
            logger.info("Request Completed")
            self.dequeue()
            
            if self.is_empty():
                logger.info("Queue Empty")
            else:
                logger.info(f"Queue\n{list(self.floor_queue)}")
                
            self.target_floor = None
            self.state = ElevatorState.DOOR_OPENING

    def _set_direction(self):
        """Sets the mechanical direction of travel."""
        if self.target_floor is not None:
            if self.target_floor > self.current_floor:
                self.direction = Direction.UP
            elif self.target_floor < self.current_floor:
                self.direction = Direction.DOWN
            else:
                self.direction = Direction.IDLE
        else:
            self.direction = Direction.IDLE

    async def broadcast_state(self):
        """Sends the continuous physical state to React."""
        state_msg = {
            "type": "elevator_state",
            "current_floor": self.current_floor,
            "target_floor": self.target_floor,
            "moving": self.moving,
            "direction": self.direction.value,
            "door": self.door.value,
            "queue": list(self.floor_queue),
            "progress": self.progress,
            "eta": self.eta
        }
        try:
            await self.websocket.send_json(state_msg)
        except Exception:
            pass

    async def broadcast_queue(self):
        """Sends the queue update immediately."""
        queue_msg = {
            "type": "queue_update",
            "queue": list(self.floor_queue)
        }
        try:
            await self.websocket.send_json(queue_msg)
        except Exception:
            pass
