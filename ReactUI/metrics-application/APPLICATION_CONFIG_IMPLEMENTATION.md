# Application Configuration Implementation

## Overview

This document describes the implementation of configurable application runtime settings for the Performance Insights Dashboard. The changes make the application host, port, and base URL configurable through environment variables instead of being hardcoded.

## Configuration Settings Added

### 1. Application Runtime Settings

The following new configuration parameters have been added to `config.py`:

```python
# Application runtime settings
APP_HOST = os.environ.get('APP_HOST', '0.0.0.0')
APP_PORT = int(os.environ.get('APP_PORT', '5000'))
APP_BASE_URL = os.environ.get('APP_BASE_URL', 'http://localhost:5000')
```

### 2. Environment Variables

Added to `env.example`:

```bash
# =============================================================================
# APPLICATION RUNTIME SETTINGS
# =============================================================================
# Host and port configuration
APP_HOST=0.0.0.0
APP_PORT=5000

# Base URL for application (used in documentation and notifications)
APP_BASE_URL=http://localhost:5000
```

## Files Modified

### 1. Configuration Files

- **`config.py`**: Added `APP_HOST`, `APP_PORT`, `APP_BASE_URL` to `BaseConfig` class
- **`env.example`**: Added application runtime settings section

### 2. Application Files

- **`app.py`**: Updated to use `config_class.APP_HOST` and `config_class.APP_PORT`
- **`app_debug.py`**: Updated to use configurable host/port with offset for debug mode

### 3. Helper Functions

- **`config.py`**: Added `get_app_url()` helper function for URL generation
- Updated configuration validator output to show new settings

## Usage Examples

### Development Environment

**Default values (.env):**
```bash
APP_HOST=0.0.0.0
APP_PORT=5000
APP_BASE_URL=http://localhost:5000
```

**Application will run on:** `http://localhost:5000`

### Production Environment

**Custom configuration (.env):**
```bash
APP_HOST=0.0.0.0
APP_PORT=8080
APP_BASE_URL=https://metrics.company.com
```

**Application will run on:** `https://metrics.company.com:8080`

### Docker Deployment

**Docker environment:**
```bash
APP_HOST=0.0.0.0
APP_PORT=3000
APP_BASE_URL=http://your-domain.com:3000
```

## Benefits

### 1. Deployment Flexibility
- Can run on any host/port combination
- Easy containerization with custom ports
- Multiple instances on same machine

### 2. Environment Separation
- Different URLs for dev/staging/production
- Load balancer friendly
- Proxy server compatible

### 3. Infrastructure Integration
- Works with reverse proxies (nginx, Apache)
- Kubernetes/Docker service discovery
- Cloud platform requirements

## Backward Compatibility

- **Default values maintained**: Existing installations continue to work
- **Documentation preserved**: localhost:5000 remains in documentation
- **Test scripts unchanged**: Development scripts still reference standard ports

## Testing

Run the test script to verify configuration:

```bash
python test_app_config.py
```

Expected output:
```
🧪 Testing Application Configuration
==================================================
📋 Configuration Values:
   APP_HOST: 0.0.0.0
   APP_PORT: 5000
   APP_BASE_URL: http://localhost:5000
   Generated URL: http://localhost:5000

✅ Configuration test completed successfully!

🔧 Testing with environment variables...
   New APP_HOST: 127.0.0.1
   New APP_PORT: 8080
   New APP_BASE_URL: http://127.0.0.1:8080
   New Generated URL: http://127.0.0.1:8080

✅ Environment variable test completed!

🎉 All configuration tests passed!
```

## Future Enhancements

This implementation provides the foundation for additional configuration parameters:

1. **HTTPS Configuration**: SSL certificate paths, TLS settings
2. **URL Prefixes**: Sub-path deployment support
3. **Multiple Interfaces**: Bind to specific network interfaces
4. **Health Check Endpoints**: Configurable health check URLs

## Troubleshooting

### Port Already in Use
```bash
# Change port in .env file
APP_PORT=5001
```

### Access from External Networks
```bash
# Ensure host is set to accept external connections
APP_HOST=0.0.0.0
```

### Reverse Proxy Setup
```bash
# Set base URL to match proxy configuration
APP_BASE_URL=https://your-domain.com/metrics
```

## Implementation Summary

The Application Configuration implementation successfully:

✅ **Makes host/port configurable** through environment variables  
✅ **Maintains backward compatibility** with existing deployments  
✅ **Provides URL generation helper** for consistent URL handling  
✅ **Updates all application entry points** to use configuration  
✅ **Includes comprehensive documentation** and testing  

This implementation follows the established configuration patterns in the codebase and provides a solid foundation for deployment flexibility. 