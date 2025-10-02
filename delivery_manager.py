"""Delivery Management System for Kitchen Game.

This module provides a comprehensive delivery management system for a cooking game,
including recipe spawning, ingredient matching, and delivery validation.

Classes:
    DeliveryConfig: Configuration settings for delivery management
    EventArgs: Base class for event arguments
    RecipeEventArgs: Event arguments for recipe-related events
    Event: Event system with error handling
    KitchenObjectSO: Immutable kitchen object data class
    RecipeSO: Recipe data class with validation
    RecipeListSO: Recipe list data class with validation
    PlateKitchenObject: Plate with validation and capacity limits
    IGameStateProvider: Interface for game state providers
    KitchenGameManager: Kitchen game manager with state management
    DeliveryStats: Statistics for delivery performance monitoring
    DeliveryManager: Main delivery management class

Example:
    >>> config = DeliveryConfig()
    >>> game_manager = KitchenGameManager()
    >>> delivery_manager = DeliveryManager(recipe_list, game_manager, config)
"""

import time
import random
import logging
from typing import List, Callable, Optional, Protocol
from dataclasses import dataclass, field
from collections import Counter
from abc import abstractmethod

__all__ = [
    'DeliveryConfig',
    'EventArgs', 
    'RecipeEventArgs',
    'Event',
    'KitchenObjectSO',
    'RecipeSO', 
    'RecipeListSO',
    'PlateKitchenObject',
    'IGameStateProvider',
    'KitchenGameManager',
    'DeliveryStats',
    'DeliveryManager'
]

# Configuration constants
@dataclass(frozen=True)
class DeliveryConfig:
    """Configuration settings for delivery management.
    
    Attributes:
        SPAWN_TIMER_MAX: Maximum time between recipe spawns in seconds
        MAX_WAITING_RECIPES: Maximum number of recipes that can wait for delivery
        UPDATE_INTERVAL: Update interval for the game loop in seconds
    """
    SPAWN_TIMER_MAX: float = 4.0
    MAX_WAITING_RECIPES: int = 4
    UPDATE_INTERVAL: float = 0.1


class EventArgs:
    """Base class for event arguments"""
    pass

@dataclass
class RecipeEventArgs(EventArgs):
    """Event arguments for recipe-related events"""
    recipe: Optional['RecipeSO'] = None
    success_count: int = 0
    failure_reason: str = ""
    timestamp: float = field(default_factory=time.time)

class Event:
    """Improved event system with error handling.
    
    This class provides a robust event system that can handle multiple
    handlers and gracefully recovers from handler failures.
    
    Attributes:
        _handlers: List of registered event handlers
        _logger: Logger instance for error reporting
    """
    
    def __init__(self) -> None:
        """Initialize the event system."""
        self._handlers: List[Callable[[object, EventArgs], None]] = []
        self._logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    def add_handler(self, handler: Callable[[object, EventArgs], None]) -> bool:
        """Add event handler with validation.
        
        Args:
            handler: Callable that accepts (sender, args) parameters
            
        Returns:
            bool: True if handler was added, False if already exists
            
        Raises:
            ValueError: If handler is not callable
        """
        if not callable(handler):
            raise ValueError("Handler must be callable")
            
        if handler not in self._handlers:
            self._handlers.append(handler)
            return True
        return False
    
    def remove_handler(self, handler: Callable[[object, EventArgs], None]) -> bool:
        """Remove event handler.
        
        Args:
            handler: The handler to remove
            
        Returns:
            bool: True if handler was removed, False if not found
        """
        try:
            self._handlers.remove(handler)
            return True
        except ValueError:
            return False
    
    def invoke(self, sender: object, args: Optional[EventArgs] = None) -> None:
        """Fire event with error handling.
        
        Args:
            sender: The object that triggered the event
            args: Event arguments, defaults to EventArgs() if None
        """
        if args is None:
            args = EventArgs()
            
        failed_handlers = []
        for handler in self._handlers[:]:
            try:
                handler(sender, args)
            except Exception as e:
                self._logger.error("Event handler failed: %s", e, exc_info=True)
                failed_handlers.append(handler)
        
        # Remove failed handlers to prevent repeated failures
        for failed_handler in failed_handlers:
            self._handlers.remove(failed_handler)
    
    def clear_handlers(self) -> None:
        """Clear all event handlers."""
        self._handlers.clear()
    
    @property
    def handler_count(self) -> int:
        """Get number of registered handlers.
        
        Returns:
            int: Number of currently registered handlers
        """
        return len(self._handlers)


@dataclass(frozen=True)
class KitchenObjectSO:
    """Kitchen object data class - immutable for better performance"""
    name: str
    object_id: int
    
    def __post_init__(self):
        """Validate input data"""
        if not self.name or not isinstance(self.name, str):
            raise ValueError("Name must be a non-empty string")
        if not isinstance(self.object_id, int) or self.object_id <= 0:
            raise ValueError("Object ID must be a positive integer")

@dataclass
class RecipeSO:
    """Recipe data class with validation"""
    name: str
    kitchen_object_so_list: List[KitchenObjectSO] = field(default_factory=list)
    
    def __post_init__(self):
        """Validate recipe data"""
        if not self.name or not isinstance(self.name, str):
            raise ValueError("Recipe name must be a non-empty string")
        if not self.kitchen_object_so_list:
            raise ValueError("Recipe must contain at least one ingredient")
        if not all(isinstance(obj, KitchenObjectSO) for obj in self.kitchen_object_so_list):
            raise ValueError("All ingredients must be KitchenObjectSO instances")
    
    @property
    def ingredient_count(self) -> int:
        """Get number of ingredients in recipe"""
        return len(self.kitchen_object_so_list)
    
    def has_ingredient(self, ingredient: KitchenObjectSO) -> bool:
        """Check if recipe contains specific ingredient"""
        return ingredient in self.kitchen_object_so_list

@dataclass
class RecipeListSO:
    """Recipe list data class with validation"""
    recipe_so_list: List[RecipeSO] = field(default_factory=list)
    
    def __post_init__(self):
        """Validate recipe list"""
        if not self.recipe_so_list:
            raise ValueError("Recipe list cannot be empty")
        if not all(isinstance(recipe, RecipeSO) for recipe in self.recipe_so_list):
            raise ValueError("All items must be RecipeSO instances")
    
    def get_random_recipe(self) -> RecipeSO:
        """Get random recipe safely"""
        if not self.recipe_so_list:
            raise ValueError("No recipes available")
        return random.choice(self.recipe_so_list)
    
    @property
    def recipe_count(self) -> int:
        """Get number of recipes"""
        return len(self.recipe_so_list)


class PlateKitchenObject:
    """Plate kitchen object with validation and capacity limits"""
    
    MAX_CAPACITY = 10  # Maximum ingredients per plate
    
    def __init__(self, max_capacity: int = MAX_CAPACITY) -> None:
        """Initialize plate with capacity limit.
        
        Args:
            max_capacity: Maximum number of ingredients the plate can hold
        """
        self._kitchen_object_so_list: List[KitchenObjectSO] = []
        self._max_capacity = max_capacity
        self._logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    def add_kitchen_object(self, kitchen_object: KitchenObjectSO) -> bool:
        """Add kitchen object with validation"""
        if kitchen_object is None:
            raise ValueError("Kitchen object cannot be None")
        
        if not isinstance(kitchen_object, KitchenObjectSO):
            raise TypeError("Object must be a KitchenObjectSO instance")
        
        if len(self._kitchen_object_so_list) >= self._max_capacity:
            self._logger.warning(
                "Plate at capacity (%d), cannot add more ingredients", 
                self._max_capacity
            )
            return False
        
        self._kitchen_object_so_list.append(kitchen_object)
        self._logger.debug("Added %s to plate", kitchen_object.name)
        return True
    
    def remove_kitchen_object(self, kitchen_object: KitchenObjectSO) -> bool:
        """Remove kitchen object from plate"""
        try:
            self._kitchen_object_so_list.remove(kitchen_object)
            return True
        except ValueError:
            return False
    
    def clear(self):
        """Clear all objects from plate"""
        self._kitchen_object_so_list.clear()
    
    def get_kitchen_object_so_list(self) -> List[KitchenObjectSO]:
        """Get kitchen object list (read-only copy)"""
        return self._kitchen_object_so_list.copy()
    
    @property
    def is_empty(self) -> bool:
        """Check if plate is empty"""
        return len(self._kitchen_object_so_list) == 0
    
    @property
    def ingredient_count(self) -> int:
        """Get number of ingredients on plate"""
        return len(self._kitchen_object_so_list)
    
    @property
    def is_full(self) -> bool:
        """Check if plate is at capacity"""
        return len(self._kitchen_object_so_list) >= self._max_capacity
    
    def __str__(self) -> str:
        ingredients = [obj.name for obj in self._kitchen_object_so_list]
        return f"Plate({len(ingredients)}/{self._max_capacity}): {', '.join(ingredients)}"


class IGameStateProvider(Protocol):
    """Interface for game state providers"""
    
    def is_game_playing(self) -> bool:
        """Check if game is in progress"""
        ...

class KitchenGameManager:
    """Kitchen game manager with proper state management"""
    
    def __init__(self) -> None:
        """Initialize the kitchen game manager."""
        self._is_game_playing = False
        self._game_start_time: Optional[float] = None
        self._logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    def is_game_playing(self) -> bool:
        """Check if game is in progress"""
        return self._is_game_playing
    
    def start_game(self) -> bool:
        """Start game with validation"""
        if self._is_game_playing:
            self._logger.warning("Game is already running")
            return False
        
        self._is_game_playing = True
        self._game_start_time = time.time()
        self._logger.info("Game started")
        return True
    
    def stop_game(self) -> bool:
        """Stop game with validation"""
        if not self._is_game_playing:
            self._logger.warning("Game is not running")
            return False
        
        self._is_game_playing = False
        if self._game_start_time:
            duration = time.time() - self._game_start_time
            self._logger.info("Game stopped after %.2f seconds", duration)
        return True
    
    @property
    def game_duration(self) -> float:
        """Get current game duration in seconds"""
        if self._game_start_time and self._is_game_playing:
            return time.time() - self._game_start_time
        return 0.0


@dataclass
class DeliveryStats:
    """Statistics for delivery performance monitoring"""
    total_attempts: int = 0
    successful_deliveries: int = 0
    failed_deliveries: int = 0
    total_recipes_spawned: int = 0
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate"""
        return self.successful_deliveries / max(1, self.total_attempts)

class DeliveryManager:
    """Delivery management class with dependency injection and improved error handling"""
    
    def __init__(self, 
                 recipe_list_so: RecipeListSO,
                 game_state_provider: IGameStateProvider,
                 config: DeliveryConfig = None):
        # Input validation
        if recipe_list_so is None:
            raise ValueError("recipe_list_so cannot be None")
        if game_state_provider is None:
            raise ValueError("game_state_provider cannot be None")
        
        self._config = config or DeliveryConfig()
        self._logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        
        # Event definitions
        self.on_recipe_spawned = Event()
        self.on_recipe_completed = Event()
        self.on_recipe_success = Event()
        self.on_recipe_failed = Event()
        
        # Dependencies
        self._recipe_list_so = recipe_list_so
        self._game_state_provider = game_state_provider
        
        # State variables
        self._waiting_recipe_so_list: List[RecipeSO] = []
        self._spawn_recipe_timer = 0.0
        self._last_update_time = time.time()
        self._stats = DeliveryStats()
        
        self._logger.info(
            "DeliveryManager initialized with %d recipes", 
            recipe_list_so.recipe_count
        )
    
    def update(self):
        """Frame update processing with improved error handling"""
        try:
            current_time = time.time()
            delta_time = current_time - self._last_update_time
            self._last_update_time = current_time
            
            # Update spawn timer
            self._spawn_recipe_timer -= delta_time
            
            # Check if it's time to spawn a new recipe
            if (self._spawn_recipe_timer <= 0.0 and 
                self._game_state_provider.is_game_playing() and 
                len(self._waiting_recipe_so_list) < self._config.MAX_WAITING_RECIPES):
                
                self._spawn_new_recipe()
                self._spawn_recipe_timer = self._config.SPAWN_TIMER_MAX
                
        except Exception as e:
            self._logger.error(f"Error in update method: {e}")
    
    def _spawn_new_recipe(self):
        """Spawn a new recipe safely"""
        try:
            new_recipe = self._recipe_list_so.get_random_recipe()
            self._waiting_recipe_so_list.append(new_recipe)
            self._stats.total_recipes_spawned += 1
            
            # Fire event with data
            event_args = RecipeEventArgs(
                recipe=new_recipe,
                success_count=self._stats.successful_deliveries
            )
            self.on_recipe_spawned.invoke(self, event_args)
            self._logger.debug("Spawned recipe: %s", new_recipe.name)
            
        except Exception as e:
            self._logger.error("Failed to spawn recipe: %s", e, exc_info=True)
    
    def deliver_recipe(self, plate_kitchen_object: PlateKitchenObject) -> bool:
        """Check if recipe ingredients match plate ingredients with improved performance"""
        try:
            # Input validation
            if not self._validate_delivery_input(plate_kitchen_object):
                return False
            
            # Get plate ingredients once
            plate_ingredients = plate_kitchen_object.get_kitchen_object_so_list()
            self._stats.total_attempts += 1
            
            # Find matching recipe
            matching_recipe_index = self._find_matching_recipe(plate_ingredients)
            
            if matching_recipe_index >= 0:
                return self._handle_successful_delivery(matching_recipe_index)
            else:
                return self._handle_delivery_failure("No matching recipe found", plate_ingredients)
                
        except Exception as e:
            self._logger.error("Unexpected error in deliver_recipe: %s", e, exc_info=True)
            return self._handle_delivery_failure(f"System error: {e}", [])
    
    def _validate_delivery_input(self, plate: PlateKitchenObject) -> bool:
        """Validate delivery input parameters"""
        if plate is None:
            self._handle_delivery_failure("Plate cannot be None")
            return False
        
        if plate.is_empty:
            self._handle_delivery_failure("Empty plate provided")
            return False
        
        if not self._waiting_recipe_so_list:
            self._handle_delivery_failure("No recipes waiting")
            return False
        
        return True
    
    def _find_matching_recipe(self, plate_ingredients: List[KitchenObjectSO]) -> int:
        """Find the index of the first matching recipe using optimized comparison"""
        plate_counter = Counter(plate_ingredients)
        
        for i, recipe in enumerate(self._waiting_recipe_so_list):
            if self._recipe_matches_plate_optimized(recipe, plate_counter):
                return i
        return -1
    
    def _recipe_matches_plate_optimized(self, recipe: RecipeSO, plate_counter: Counter) -> bool:
        """Optimized recipe matching using Counter for O(n) performance"""
        # Quick count check first
        if recipe.ingredient_count != sum(plate_counter.values()):
            return False
        
        # Use Counter for efficient comparison
        recipe_counter = Counter(recipe.kitchen_object_so_list)
        return recipe_counter == plate_counter
    
    def _handle_successful_delivery(self, recipe_index: int) -> bool:
        """Handle successful recipe delivery"""
        try:
            completed_recipe = self._waiting_recipe_so_list.pop(recipe_index)
            self._stats.successful_deliveries += 1
            
            # Create detailed event args
            event_args = RecipeEventArgs(
                recipe=completed_recipe,
                success_count=self._stats.successful_deliveries
            )
            
            # Fire success events
            self.on_recipe_completed.invoke(self, event_args)
            self.on_recipe_success.invoke(self, event_args)
            
            self._logger.info(f"Successfully delivered recipe: {completed_recipe.name}")
            return True
            
        except (IndexError, Exception) as e:
            self._logger.error(f"Error handling successful delivery: {e}")
            return False
    
    def _handle_delivery_failure(self, reason: str, plate_ingredients: List[KitchenObjectSO] = None) -> bool:
        """Handle delivery failure with detailed logging"""
        self._stats.failed_deliveries += 1
        
        # Create failure event args
        event_args = RecipeEventArgs(
            failure_reason=reason,
            success_count=self._stats.successful_deliveries
        )
        
        # Fire failure event
        self.on_recipe_failed.invoke(self, event_args)
        
        # Log failure with context
        if plate_ingredients:
            ingredient_names = [obj.name for obj in plate_ingredients]
            self._logger.warning(f"Delivery failed: {reason}. Plate had: {ingredient_names}")
        else:
            self._logger.warning(f"Delivery failed: {reason}")
        
        return False
    
    def get_waiting_recipe_so_list(self) -> List[RecipeSO]:
        """Get waiting recipe list (read-only copy)"""
        return self._waiting_recipe_so_list.copy()
    
    def get_successful_recipes_amount(self) -> int:
        """Get number of successful recipes"""
        return self._stats.successful_deliveries
    
    def get_delivery_stats(self) -> DeliveryStats:
        """Get comprehensive delivery statistics"""
        return self._stats
    
    def get_waiting_recipe_count(self) -> int:
        """Get number of waiting recipes"""
        return len(self._waiting_recipe_so_list)
    
    def clear_waiting_recipes(self):
        """Clear all waiting recipes (useful for testing)"""
        self._waiting_recipe_so_list.clear()
        self._logger.info("Cleared all waiting recipes")
    
    def get_recipe_by_name(self, recipe_name: str) -> Optional[RecipeSO]:
        """Find a waiting recipe by name"""
        if not recipe_name:
            return None
        
        for recipe in self._waiting_recipe_so_list:
            if recipe.name.lower() == recipe_name.lower():
                return recipe
        return None


def main() -> None:
    """Main function demonstrating the delivery management system."""
    # Setup logging
    logging.basicConfig(
        level=logging.INFO, 
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    logger = logging.getLogger(__name__)
    
    try:
        # Create sample data with validation
        tomato = KitchenObjectSO("Tomato", 1)
        lettuce = KitchenObjectSO("Lettuce", 2)
        bread = KitchenObjectSO("Bread", 3)
        cheese = KitchenObjectSO("Cheese", 4)
        
        # Sample recipes
        sandwich_recipe = RecipeSO("Sandwich", [bread, lettuce, tomato])
        salad_recipe = RecipeSO("Salad", [lettuce, tomato])
        cheese_sandwich_recipe = RecipeSO("Cheese Sandwich", [bread, lettuce, tomato, cheese])
        
        recipe_list = RecipeListSO([sandwich_recipe, salad_recipe, cheese_sandwich_recipe])
        
        # Initialize managers with dependency injection
        game_manager = KitchenGameManager()
        config = DeliveryConfig()
        delivery_manager = DeliveryManager(recipe_list, game_manager, config)
        
        # Set up enhanced event handlers
        def on_recipe_spawned(sender, args: RecipeEventArgs):
            recipe_name = args.recipe.name if args.recipe else "Unknown"
            print(f"🍽️  New recipe spawned: {recipe_name}")
        
        def on_recipe_success(sender, args: RecipeEventArgs):
            recipe_name = args.recipe.name if args.recipe else "Unknown"
            print(f"✅ Recipe delivery successful: {recipe_name} (Total: {args.success_count})")
        
        def on_recipe_failed(sender, args: RecipeEventArgs):
            reason = args.failure_reason or "Unknown reason"
            print(f"❌ Recipe delivery failed: {reason}")
        
        # Register event handlers
        delivery_manager.on_recipe_spawned.add_handler(on_recipe_spawned)
        delivery_manager.on_recipe_success.add_handler(on_recipe_success)
        delivery_manager.on_recipe_failed.add_handler(on_recipe_failed)
        
        # Start the game
        print("🎮 Starting game...")
        game_manager.start_game()
        
        # Run simulation for 5 seconds
        print("⏱️  Running simulation...")
        start_time = time.time()
        while time.time() - start_time < 5:
            delivery_manager.update()
            time.sleep(config.UPDATE_INTERVAL)
        
        # Display statistics
        stats = delivery_manager.get_delivery_stats()
        print(f"\\n📊 Simulation Results:")
        print(f"   Waiting recipes: {delivery_manager.get_waiting_recipe_count()}")
        print(f"   Recipes spawned: {stats.total_recipes_spawned}")
        print(f"   Game duration: {game_manager.game_duration:.2f}s")
        
        # Test delivery scenarios
        print("\\n🧪 Testing delivery scenarios...")
        
        # Test successful delivery
        plate1 = PlateKitchenObject()
        plate1.add_kitchen_object(bread)
        plate1.add_kitchen_object(lettuce) 
        plate1.add_kitchen_object(tomato)
        
        print(f"\\n🍽️  Delivering: {plate1}")
        success = delivery_manager.deliver_recipe(plate1)
        print(f"Result: {'Success' if success else 'Failed'}")
        
        # Test failed delivery (wrong ingredients)
        plate2 = PlateKitchenObject()
        plate2.add_kitchen_object(cheese)
        plate2.add_kitchen_object(bread)
        
        print(f"\\n🍽️  Delivering: {plate2}")
        success = delivery_manager.deliver_recipe(plate2)
        print(f"Result: {'Success' if success else 'Failed'}")
        
        # Test empty plate
        empty_plate = PlateKitchenObject()
        print(f"\\n🍽️  Delivering: {empty_plate}")
        success = delivery_manager.deliver_recipe(empty_plate)
        print(f"Result: {'Success' if success else 'Failed'}")
        
        # Final statistics
        final_stats = delivery_manager.get_delivery_stats()
        print(f"\\n📈 Final Statistics:")
        print(f"   Total delivery attempts: {final_stats.total_attempts}")
        print(f"   Successful deliveries: {final_stats.successful_deliveries}")
        print(f"   Failed deliveries: {final_stats.failed_deliveries}")
        print(f"   Success rate: {final_stats.success_rate:.2%}")
        print(f"   Remaining waiting recipes: {delivery_manager.get_waiting_recipe_count()}")
        
        # Stop the game
        game_manager.stop_game()
        print("\\n🎮 Game stopped")
        
    except Exception as e:
        logger.error("Error in main execution: %s", e, exc_info=True)
        print(f"❌ Application error: {e}")


if __name__ == "__main__":
    main()