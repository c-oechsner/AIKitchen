# ros2_robokitchen

## mic_node 

"pixel_ring" must be installed via `sudo python3 -m pip install pixel_ring --break-system-packages` if not installed

## transcription_node 

We need CUDA 12.9 and have to make sure that we have a sm_120 architecture support with the installed torch version 
this one works 
´sudo python3 -m pip install torch torchvision torchaudio \
  --index-url https://download.pytorch.org/whl/cu128  --break-system-packages´


## Resource to check for packages that rosdep can manage

https://github.com/ros/rosdistro/blob/master/rosdep/python.yaml
https://github.com/ros/rosdistro/blob/master/rosdep/base.yaml

When you run into errors with pip and externally managed env use the following command to install the listed dependencies in package.xml anyway 
`PIP_BREAK_SYSTEM_PACKAGES=1 rosdep install --from-paths src --ignore-src -r -y`


# kitchen_db
Relies on a running MongoDB instance. The easiest way to install is using Docker:
`
# Install Docker
sudo apt-get update
sudo apt-get install ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
sudo apt-get install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# Install and start Mongo Container
mkdir -p ~/routine_database/db
sudo docker run -d \
  --name kitchendb \
  -p 27017:27017 \
  -v kitchendb_data:~/routine_database/db \
  mongo:noble
`