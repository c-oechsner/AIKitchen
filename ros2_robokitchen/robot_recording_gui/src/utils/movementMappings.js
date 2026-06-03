/**
 * Movement direction mappings for converting new UI directions to ROS commands
 * These mappings maintain compatibility with the existing ROS movement system
 */

// Linear movement mappings
export const LINEAR_COMMANDS = {
    forward: 'w',    // towards wall
    backward: 's',   // away from wall
    left: 'a',       // left (parallel to wall)
    right: 'd',      // right (parallel to wall)
    up: 'r',         // up
    down: 'f',       // down
};

// Rotational movement mappings
export const ROTATIONAL_COMMANDS = {
    'ry+': 'u',      // pitch up (positive Y rotation)
    'ry-': 'j',      // pitch down (negative Y rotation)
    'rz+': 'k',      // yaw left (positive Z rotation - counterclockwise)
    'rz-': 'h',      // yaw right (negative Z rotation - clockwise)
    'rx+': 'n',      // roll left (positive X rotation - counterclockwise)
    'rx-': 'm',      // roll right (negative X rotation - clockwise)
};

/**
 * Converts a linear movement direction to the corresponding ROS command
 * @param {string} direction - The direction from the new UI (forward, backward, left, right, up, down)
 * @returns {string|null} - The corresponding ROS command character or null if invalid
 */
export const getLinearCommand = (direction) => {
    return LINEAR_COMMANDS[direction] || null;
};

/**
 * Converts a rotational movement direction to the corresponding ROS command
 * @param {string} direction - The direction from the new UI (rx+, rx-, ry+, ry-, rz+, rz-)
 * @returns {string|null} - The corresponding ROS command character or null if invalid
 */
export const getRotationalCommand = (direction) => {
    return ROTATIONAL_COMMANDS[direction] || null;
};

/**
 * Validates if a direction is a valid linear movement
 * @param {string} direction - The direction to validate
 * @returns {boolean} - True if valid linear direction
 */
export const isValidLinearDirection = (direction) => {
    return direction in LINEAR_COMMANDS;
};

/**
 * Validates if a direction is a valid rotational movement
 * @param {string} direction - The direction to validate
 * @returns {boolean} - True if valid rotational direction
 */
export const isValidRotationalDirection = (direction) => {
    return direction in ROTATIONAL_COMMANDS;
};

export default {
    LINEAR_COMMANDS,
    ROTATIONAL_COMMANDS,
    getLinearCommand,
    getRotationalCommand,
    isValidLinearDirection,
    isValidRotationalDirection,
};
