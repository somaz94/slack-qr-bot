"""Health check routes

`/healthz` answers for the process only and is what the probes use: probing
`/health` let a Slack outage restart a pod that was working fine. `/health`
stays as the diagnostic view, Slack connection included.
"""

import logging
from flask import Blueprint

from ..services import check_slack_connection
from ..utils import respond, success_response, error_response

logger = logging.getLogger(__name__)

health_bp = Blueprint('health', __name__)


@health_bp.route('/healthz', methods=['GET'])
def liveness_check():
    """
    Liveness and readiness probe; never calls Slack
    ---
    tags:
      - Health
    responses:
      200:
        description: The process is serving requests
        schema:
          type: object
          properties:
            code:
              type: integer
              example: 200
            message:
              type: string
              example: "Service is alive"
            data:
              type: object
              properties:
                status:
                  type: string
                  example: "alive"
            payLoad:
              type: object
    """
    return respond(success_response("Service is alive", data={"status": "alive"}))


@health_bp.route('/health', methods=['GET'])
def health_check():
    """
    Health check endpoint (detailed)
    ---
    tags:
      - Health
    responses:
      200:
        description: Service is operating normally
        schema:
          type: object
          properties:
            code:
              type: integer
              example: 200
            message:
              type: string
              example: "Service is healthy"
            data:
              type: object
              properties:
                status:
                  type: string
                  example: "healthy"
                slack_connection:
                  type: object
                  properties:
                    connected:
                      type: boolean
                      example: true
                    team:
                      type: string
                      example: "My Workspace"
            payLoad:
              type: object
      503:
        description: Service degraded
        schema:
          type: object
          properties:
            code:
              type: integer
              example: 503
            message:
              type: string
              example: "Service degraded - Slack connection failed"
            data:
              type: object
              properties:
                status:
                  type: string
                  example: "unhealthy"
                slack_connection:
                  type: object
                  properties:
                    connected:
                      type: boolean
                      example: false
                    error:
                      type: string
                      example: "invalid_auth"
            payLoad:
              type: object
    """
    slack_status = check_slack_connection()

    if slack_status['connected']:
        return respond(success_response(
            "Service is healthy",
            data={
                "status": "healthy",
                "slack_connection": slack_status
            }
        ))
    else:
        return respond(error_response(
            503,
            "Service degraded - Slack connection failed",
            data={
                "status": "unhealthy",
                "slack_connection": slack_status
            }
        ))
