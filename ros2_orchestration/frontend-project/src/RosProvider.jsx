import React from "react";
import ROSLIB from "roslib";

const CALL_SERVICE = "/my/service/topic";
const SUBSCRIBE_TOPIC = "/my/subscribe/topic";
const PUBLISH_TOPIC = "/my/publish/topic";

const StatusContext = React.createContext();

export const RosProvider = ({ children, ros }) => {
  const [myVar, setMyVar] = React.useState(""); // eg. global string
  const [thatValue, setThatValue] = React.useState(0);

  // call a service
  const myService = new ROSLIB.Service({
    ros: ros,
    name: CALL_SERVICE,
    serviceType: `kitchen_helpers/srv/JSONMessages`,
  });
  const callMyService = async (var1, var2) => {
    var req = { request: JSON.stringify({ var1: var1, var2: var2 }) };
    const res = await new Promise((resolve, reject) => {
      myService.callService(
        new ROSLIB.ServiceRequest(req),
        (response) => resolve(response),
        (error) => reject(error)
      );
    });
    var result = JSON.parse(res.response);
    if (result["success"]) {
      setMyVar(result["result"]);
    } else window.alert(result["result"]);

    // subscribe a topic
    const mySubscriber = new ROSLIB.Topic({
      ros: ros,
      name: SUBSCRIBE_TOPIC,
      messageType: "std_msgs/Float32",
    });
    mySubscriber.subscribe((message) => setThatValue(message.data));
  };

  // publish a topic
  const myPublisher = new ROSLIB.Topic({
    ros: ros,
    name: PUBLISH_TOPIC,
    messageType: "std_msgs/Bool",
  });
  const publishToTopic = (isCool) => {
    // message = { data: isCool };
    myPublisher.publish("test");
  };

  return (
    <StatusContext.Provider
      value={{ myVar, setMyVar, thatValue, callMyService, publishToTopic }}
    >
      {children}
    </StatusContext.Provider>
  );
};

export const useRos = () => {
  const context = React.useContext(StatusContext);
  if (!context) {
    throw new Error("useStatus must be used within a StatusProvider");
  }
  return context;
};
