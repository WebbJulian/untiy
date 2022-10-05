# L1 Blockchain Deployment Guide

## Prerequisites

- Python 3.8+
- pip (Python package manager)
- Git

## Quick Start

1. **Clone the repository**
   ```bash
   git clone https://github.com/WebbJulian/untiy.git
   cd L1
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run setup script**
   ```bash
   python scripts/setup.py
   ```

4. **Start the node**
   ```bash
   python src/main.py
   ```

## Configuration

The blockchain can be configured using command line arguments or a config file.

### Command Line Arguments

- `--node-id`: Node identifier
- `--port`: Network port
- `--bootstrap`: Bootstrap peer addresses
- `--max-validators`: Maximum number of validators
- `--min-stake`: Minimum stake required

### Example

```bash
python src/main.py --node-id node1 --port 8080 --bootstrap 127.0.0.1:8081
```

## Docker Deployment

1. **Build Docker image**
   ```bash
   docker build -t l1-blockchain .
   ```

2. **Run container**
   ```bash
   docker run -p 8080:8080 l1-blockchain
   ```

## Production Deployment

For production deployment, consider:

- Using a process manager like systemd
- Setting up monitoring and logging
- Configuring firewall rules
- Setting up backup procedures
- Using load balancers for high availability
