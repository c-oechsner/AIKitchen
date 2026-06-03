import React from 'react';
import ROSLIB from 'roslib';

const REC_NEW_TOPIC = "/routine/rec/new";
const REC_ADD_TOPIC = "/routine/rec/add";
const REC_SAVE_TOPIC = "/routine/rec/save";
const REC_LOAD_TOPIC = "/routine/rec/load";
const DB_GETID_TOPIC = "/routines/database/by_id";
const DB_GET_ROUTINES = "/routines/database/list";
const DB_SNAPS = "/routines/database/snap";
const REC_REMOVE_TOPIC = "/routine/rec/move";
const REC_DELETE_ROUTINE_TOPIC = "/routine/rec/delete";
const REC_MOVE_TO_STEP_TOPIC = "/routine/rec/movetostep";
const REC_SAVE_SNAP_TOPIC = "/routine/rec/fav"; // fixed: leading slash
//const REC_READY_TOPIC = "/routine/rec/ready";
const REC_COPY_TOPIC = "/routine/rec/copy";
const REC_MV_GRIPPER_TOPIC = "/routine/rec/gripper";



const StatusContext = React.createContext();

// ---------- DEBUG/UTILS ----------
const JSON_SRV = 'ros2_custom_messages/srv/RoutineMgmt';
const DEBUG = true;

class ServiceTimeoutError extends Error {
    constructor({ service, ms, request, label }) {
        super(`Timeout waiting for ${service} (${ms}ms)`);
        this.name = 'ServiceTimeoutError';
        this.service = service;
        this.ms = ms;
        this.request = request;
        this.label = label;
    }
}

function debugLog(...args) {
    if (DEBUG) console.log('[roslib]', ...args);
}

function makeJsonService(ros, name, timeoutMs) {
    // roslibjs enforces its own timeout unless you override it
    return new ROSLIB.Service({
        ros,
        name,
        serviceType: JSON_SRV,
        timeout: timeoutMs ?? 10000, // ms
    });
}

// rosapi helpers (require rosapi to be running alongside rosbridge)
function makeRosApi(ros) {
    return {
        services: new ROSLIB.Service({
            ros, name: '/rosapi/services', serviceType: 'rosapi/Services'
        }),
        serviceType: new ROSLIB.Service({
            ros, name: '/rosapi/service_type', serviceType: 'rosapi/ServiceType'
        })
    };
}

async function serviceExists(ros, name, expectedType, timeoutMs = 1500) {
    const api = makeRosApi(ros);
    const t0 = performance.now();

    const listed = await new Promise((resolve, reject) => {
        const timer = setTimeout(() => reject(new Error('rosapi/services timeout')), timeoutMs);
        try {
            api.services.callService(new ROSLIB.ServiceRequest({}), (res) => {
                clearTimeout(timer);
                resolve(res.services?.includes(name));
            }, (err) => { clearTimeout(timer); reject(err); });
        } catch (err) {
            clearTimeout(timer);
            debugLog('⨯ synchronous callService error (services)', name, err);
            reject(err);
        }
    });

    if (!listed) return false;
    if (!expectedType) return true;

    const type = await new Promise((resolve, reject) => {
        const timer = setTimeout(() => reject(new Error('rosapi/service_type timeout')), timeoutMs);
        try {
            api.serviceType.callService(new ROSLIB.ServiceRequest({ service: name }), (res) => {
                clearTimeout(timer);
                resolve(res.type);
            }, (err) => { clearTimeout(timer); reject(err); });
        } catch (err) {
            clearTimeout(timer);
            debugLog('⨯ synchronous callService error (service_type)', name, err);
            reject(err);
        }
    });

    debugLog(`rosapi check ${name} -> ${type} in ${Math.round(performance.now() - t0)}ms`);
    return type === expectedType;
}

async function callJSONService({ ros, serviceName, payload, label, timeoutMs = 10000 }) {
    // optional preflight: confirm the service is actually there and of the expected type
    let preflightErr = null;
    const ok = await serviceExists(ros, serviceName, JSON_SRV, 1200).catch((e) => {
        preflightErr = e;
        debugLog('serviceExists preflight failed for', serviceName, e);
        return false;
    });
    if (!ok) {
        // prefer to surface the original error when available for easier debugging
        if (preflightErr) throw preflightErr;
        throw new Error(`Service not available: ${serviceName}`);
    }

    const svc = makeJsonService(ros, serviceName);
    const callId = `${serviceName}#${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 7)}`;
    let requestBody;
    try {
        requestBody = JSON.stringify(payload ?? {});
    } catch (err) {
        // Log detailed diagnostic info to help find circular references
        console.error('JSON.stringify failed for service payload', { serviceName, label, payload, err });
        // Also print a shallow summary (keys -> typeof / constructor) to help identify the offending field
        try {
            const shallow = {};
            for (const k of Object.keys(payload || {})) {
                try {
                    const v = payload[k];
                    shallow[k] = { type: typeof v, ctor: v && v.constructor ? v.constructor.name : null };
                } catch (e) {
                    shallow[k] = { error: e && e.message };
                }
            }
            console.error('payload shallow summary', shallow);
        } catch (e) {
            console.error('failed to summarize payload', e);
        }
        // Attempt a safe stringify that replaces circular refs and functions with placeholders
        const getCircularReplacer = () => {
            const seen = new WeakSet();
            return (key, value) => {
                if (typeof value === 'object' && value !== null) {
                    if (seen.has(value)) return `[Circular:${key || 'root'}]`;
                    seen.add(value);
                }
                if (typeof value === 'function') return `[Function:${value.name || 'anonymous'}]`;
                return value;
            };
        };
        try {
            requestBody = JSON.stringify(payload ?? {}, getCircularReplacer());
            console.warn('Used circular-replacer stringify for payload; original payload contained circular refs.');
        } catch (err2) {
            // As a last resort, send an empty object and surface the error
            console.error('Safe stringify also failed', err2);
            requestBody = JSON.stringify({});
        }
    }
    const request = { request: requestBody };
    debugLog('→ call', callId, serviceName, payload);

    const t0 = performance.now();
    return new Promise((resolve, reject) => {
        const timer = setTimeout(() => {
            const err = new ServiceTimeoutError({ service: serviceName, ms: timeoutMs, request, label });
            debugLog('⨯ timeout', callId, serviceName, `${timeoutMs}ms`, request);
            reject(err);
        }, timeoutMs);

        svc.callService(
            new ROSLIB.ServiceRequest(request),
            (res) => {
                clearTimeout(timer);
                const dt = Math.round(performance.now() - t0);
                let parsed;
                try { parsed = JSON.parse(res.response); }
                catch (e) {
                    debugLog('⨯ bad-json', callId, serviceName, res?.response);
                    return reject(new Error(`Bad JSON from ${serviceName}`));
                }
                debugLog('✓ reply', callId, serviceName, `${dt}ms`, parsed);
                resolve(parsed);
            },
            (err) => {
                clearTimeout(timer);
                const dt = Math.round(performance.now() - t0);
                debugLog('⨯ error', callId, serviceName, `${dt}ms`, err);
                reject(err);
            }
        );
    });
}

// ---------- PROVIDER ----------
export const RosProvider = ({ children, ros }) => {
    const [routineID, setId] = React.useState("");
    const [creator, setCreator] = React.useState("");
    const [routineName, setRoutineName] = React.useState("");
    const [description, setDescription] = React.useState("");
    const [steps, setSteps] = React.useState([]);
    const [isMoving, setIsMoving] = React.useState(false);
    const [elmoState, setEmoState] = React.useState({ online: false, calibrated: false }); // currently unused, kept for future
    const [robotState, setRobotState] = React.useState({ online: false, error: false });   // currently unused, kept for future
    const [serviceHealth, setServiceHealth] = React.useState({});

    const resetAll = () => {
        console.log("Resetting all");
        setId("");
        setCreator("");
        setRoutineName("");
        setDescription("");
        setSteps([]);
    };

    // Optional: poll for required services to be advertised
    const REQUIRED = React.useMemo(() => ([
        REC_NEW_TOPIC,
        REC_ADD_TOPIC,
        REC_SAVE_TOPIC,
        REC_LOAD_TOPIC,
        DB_GETID_TOPIC,
        DB_GET_ROUTINES,
        DB_SNAPS,
        REC_REMOVE_TOPIC,
        REC_DELETE_ROUTINE_TOPIC,
        REC_MOVE_TO_STEP_TOPIC,
        REC_SAVE_SNAP_TOPIC,
        REC_MV_GRIPPER_TOPIC,
    ]), []);

    React.useEffect(() => {
        let alive = true;
        async function poll() {
            if (!ros) return;
            const status = {};
            for (const name of REQUIRED) {
                // don’t throw: just record availability
                const ok = await serviceExists(ros, name, JSON_SRV).catch(() => false);
                status[name] = ok;
            }
            if (alive) setServiceHealth(status);
            if (alive) setTimeout(poll, 20000);
        }
        poll();
        return () => { alive = false; };
    }, [ros, REQUIRED]);

    // ----- Service wrappers using callJSONService -----

    const addNewStep = async () => {
        const result = await callJSONService({
            ros, serviceName: REC_ADD_TOPIC, payload: {}, label: 'addNewStep'
        });
        if (result.success) {
            setId(result.id);
            await getFromDB(result.id);
        } else {
            window.alert(result.result);
        }
    };

    const moveGripper = async (direction) => {
        await callJSONService({
            ros, serviceName: REC_MV_GRIPPER_TOPIC, payload: { direction }, label: 'moveGripper', timeoutMs: 3000
        });
    };

    const getRoutines = async () => {
        return await callJSONService({
            ros, serviceName: DB_GET_ROUTINES, payload: {}, label: 'getRoutines'
        });
    };

    const deleteRoutine = async (objID, isSnap) => {
        const result = await callJSONService({
            ros, serviceName: REC_DELETE_ROUTINE_TOPIC, payload: { id: objID, is_snap: isSnap }, label: 'deleteRoutine'
        });
        if (result.success) {
            window.alert(result.result);
            resetAll();
        } else {
            window.alert(result.result || "Failed to delete.");
        }
    };

    const moveStep = async (index, newindex = null) => {
        if (isMoving) {
            window.alert("Robot is already moving.");
            return;
        }
        setIsMoving(true);
        try {
            const result = await callJSONService({
                ros, serviceName: REC_REMOVE_TOPIC, payload: { index, moveto: newindex }, label: 'moveStep', timeoutMs: 20000
            });
            if (result.success) {
                await getFromDB(result.id);
            } else {
                window.alert(result.result || "Failed to move step.");
            }
        } finally {
            setIsMoving(false);
        }
    };

    const saveSnap = async (index, snapName = "", snapDesc = "") => {
        const result = await callJSONService({
            ros, serviceName: REC_SAVE_SNAP_TOPIC, payload: { index, name: snapName, description: snapDesc }, label: 'saveSnap'
        });
        if (!result.success) {
            window.alert(result.result || "Failed to save favourite.");
        } else {
            console.log("Saved Snapshot with ID", result.id);
        }
    };

    const copyRoutine = async () => {
        const result = await callJSONService({
            ros, serviceName: REC_COPY_TOPIC, payload: {}, label: 'copyRoutine'
        });
        if (!result.success) {
            window.alert(result.result || "Failed to copy routine.");
        } else {
            console.log("Created copy with ID", result.id);
            await getFromDB(result.id);
        }
    };

    const listSnaps = async () => {
        return await callJSONService({
            ros,
            serviceName: DB_SNAPS,
            payload: { id: null, delete: false, list: true, scenario: null },
            label: 'listSnaps'
        });
    };

    const playStep = async (index) => {
        const result = await callJSONService({
            ros, serviceName: REC_MOVE_TO_STEP_TOPIC, payload: { index }, label: 'playStep', timeoutMs: 20000
        });
        if (!result.success) {
            window.alert(result.result || "Failed to play step.");
        }
    };

    const insertStep = async (index = null, snap_id = null) => {
        const result = await callJSONService({
            ros, serviceName: REC_ADD_TOPIC, payload: { index, snap_id }, label: 'insertStep'
        });
        if (result.success) {
            await getFromDB(result.id);
        } else {
            window.alert(result.result);
        }
    };

    const newRoutine = async () => {
        const result = await callJSONService({
            ros,
            serviceName: REC_NEW_TOPIC,
            payload: { name: routineName, description, creator },
            label: 'newRoutine'
        });
        if (result.success) {
            await getFromDB(result.id);
        } else {
            window.alert(result.result);
        }
    };

    const loadRoutine = async (rID) => {
        const result = await callJSONService({
            ros, serviceName: REC_LOAD_TOPIC, payload: { id: rID, is_snap: false }, label: 'loadRoutine'
        });
        debugLog('loadRoutine raw result', result);
    };

    // Save routine: always read the current values from React state to match how `creator` is processed
    const saveRoutine = async () => {
        const payload = {
            name: routineName == null ? '' : String(routineName),
            id: routineID == null ? '' : String(routineID),
            creator: creator == null ? '' : String(creator),
            description: description == null ? '' : String(description),
        };

        const entry = await callJSONService({
            ros,
            serviceName: REC_SAVE_TOPIC,
            payload,
            label: 'saveRoutine'
        });
        if (entry?.id) setId(entry.id);
    };

    const getFromDB = async (rID) => {
        const result = await callJSONService({
            ros, serviceName: DB_GETID_TOPIC, payload: { id: rID }, label: 'getFromDB'
        });

        if (!result.success) {
            console.log("Received error for request", { id: rID }, result.result);
            return;
        }

        const data = result.result;
        if (data.id !== routineID) setId(data.id);
        if (data.creator !== creator) setCreator(data.creator);
        if (data.description !== description) setDescription(data.description);
        if (data.name !== routineName) setRoutineName(data.name);

        const length = data.joints.length;
        const newSteps = [];
        for (let i = 0; i < length; i++) {
            newSteps.push({
                joints: data.joints[i],
                points: data.points[i],
                gripper: data.gripper[i],
                lift: data.lift[i],
                carriage: data.carriage[i],
            });
        }
        setSteps(newSteps);
    };

    return (
        <StatusContext.Provider value={{
            routineID, setId,
            creator, setCreator,
            description, setDescription,
            steps, setSteps,
            routineName, setRoutineName,
            addNewStep, getRoutines, deleteStep: moveStep, moveStep,
            saveSnap, listSnaps, playStep, insertStep,
            newRoutine, loadRoutine, saveRoutine, copyRoutine, deleteRoutine, getFromDB,
            moveGripper,
            serviceHealth, // optional: for UI visibility
        }}>
            {children}
        </StatusContext.Provider>
    );
};

export const useRos = () => {
    const context = React.useContext(StatusContext);
    if (!context) {
        throw new Error('useStatus must be used within a StatusProvider');
    }
    return context;
};
