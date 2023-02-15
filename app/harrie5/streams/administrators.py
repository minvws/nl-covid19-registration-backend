import queue
from app.harrie5.config import config
from app.harrie5.streams.stream import Stream
from app.harrie5.modules.dbwriter import DatabaseUpdateWriter, DatabaseWriter
from app.harrie5.modules.dbreader import DatabaseReader
from app.harrie5.modules.post import Post
from app.harrie5.modules.get import SimpleGet
from app.harrie5.modules.error import ErrorHandler
from app.harrie5.models.updateadminjob import UpdateAdminJob
from app.harrie5.models.createadminjob import CreateAdminJob
from app.harrie5.models.activateadminjob import ActivateAdminJob
from app.harrie5.modules.sqlqueuevalidator import SqlQueueValidator
from app.harrie5.models.createorganisationjob import CreateOrganisationJob
from app.harrie5.models.updateorganisationjob import UpdateOrganisationJob
from app.harrie5.models.accountjobsyncrequest import AccountJobSyncRequest
from app.harrie5.models.resetcredentialsadminjob import ResetCredentialsAdminJob
from app.harrie5.models.cleaninitialcredentialsjob import CleanInitialCredentialsJob
from app.harrie5.models.deactivateadminjob import DeactivateAdminJob


def create_threads():  # pylint: disable=too-many-locals
    queue_limit = int(config['main']['queuelimit'])

    # All jobs with errors
    error_queue = queue.Queue()

    # All create admin jobs
    create_admin_jobs = queue.Queue()

    # Queue containing all filtered admin jobs
    filtered_create_admin_jobs = queue.Queue()

    # All account jobs that contain information from the frontend (harrie-4)
    frontend_processed_jobs = queue.Queue(queue_limit)

    # All 'create' account jobs that have been resolved
    create_finalized_jobs = queue.Queue(queue_limit)

    # create_update_id_jobs
    create_update_id_jobs = queue.Queue(queue_limit)

    # All 'clean initial credentials jobs'
    clean_initial_credentials_jobs = queue.Queue()

    # All 'clean initial credentials' jobs that have been resolved
    clean_finalized_jobs = queue.Queue(queue_limit)

    # All 'update details' jobs
    update_admin_jobs = queue.Queue()

    # Reset credentials jobs
    reset_credentials_jobs = queue.Queue()
    reset_frontend_processed_jobs = queue.Queue(queue_limit)
    reset_written_jobs = queue.Queue(queue_limit)

    # All 'update details' jobs that have been resolved
    update_finalized_jobs = queue.Queue(queue_limit)

    # Organisations unsynched with harrie-4
    unsynched_organisation_jobs = queue.Queue()

    frontend_synced_organisation_jobs = queue.Queue(queue_limit)

    unsynched_update_organisation_jobs = queue.Queue(queue_limit)
    frontend_updated_organisation_jobs = queue.Queue(queue_limit)

    # Syncing account jobs from frontend_db to backend_db
    unsynced_account_jobs = queue.Queue(queue_limit)
    written_account_jobs = queue.Queue(queue_limit)

    activate_admin_jobs = queue.Queue()
    deactivate_admin_jobs = queue.Queue()
    frontend_activate_admin_jobs = queue.Queue(queue_limit)
    resolved_activate_admin_jobs = queue.Queue(queue_limit)
    frontend_deactivate_admin_jobs = queue.Queue(queue_limit)
    resolved_deactivate_admin_jobs = queue.Queue(queue_limit)

    return [
        # Create administrator path
        # Get 'create' account jobs
        DatabaseReader(CreateAdminJob, error_queue, create_admin_jobs),
        # Filter out admin Jobs without an existing organisation, the organisation needs to be created first
        SqlQueueValidator(CreateAdminJob, create_admin_jobs, filtered_create_admin_jobs),
        # Create admins in harrie-4
        Post(CreateAdminJob, error_queue, filtered_create_admin_jobs, frontend_processed_jobs),
        # Create zeiko administrators
        DatabaseWriter(CreateAdminJob, error_queue, frontend_processed_jobs, create_update_id_jobs),
        # Update user_ids on the jobs, so that keiko can find them
        DatabaseWriter(CreateAdminJob, error_queue, create_update_id_jobs, create_finalized_jobs),
        # Resolve 'create' jobs
        DatabaseUpdateWriter(CreateAdminJob, error_queue, create_finalized_jobs),
        # Clean credentials path
        # Get 'clean credentials' account jobs
        DatabaseReader(CleanInitialCredentialsJob, error_queue, clean_initial_credentials_jobs),
        # Execute clean credentials jobs
        DatabaseWriter(CleanInitialCredentialsJob, error_queue, clean_initial_credentials_jobs, clean_finalized_jobs),
        # Resolve 'clean' jobs
        DatabaseUpdateWriter(CleanInitialCredentialsJob, error_queue, clean_finalized_jobs),
        # Update administrator path
        # Get 'update details' account jobs
        DatabaseReader(UpdateAdminJob, error_queue, update_admin_jobs),
        # Execute update details jobs
        DatabaseWriter(UpdateAdminJob, error_queue, update_admin_jobs, update_finalized_jobs),
        # Resolve 'update details' jobs
        DatabaseUpdateWriter(UpdateAdminJob, error_queue, update_finalized_jobs),
        # Reset credentials path
        # Get 'reset credentials' account jobs
        DatabaseReader(ResetCredentialsAdminJob, error_queue, reset_credentials_jobs),
        # Update admins in harrie-4
        Post(ResetCredentialsAdminJob, error_queue, reset_credentials_jobs, reset_frontend_processed_jobs),
        DatabaseWriter(ResetCredentialsAdminJob, error_queue, reset_frontend_processed_jobs, reset_written_jobs),
        # Update admins in backend db
        DatabaseUpdateWriter(ResetCredentialsAdminJob, error_queue, reset_written_jobs),
        # Create Organisations
        # Read unsynchronized organisations from database
        DatabaseReader(CreateOrganisationJob, error_queue, unsynched_organisation_jobs),
        # Synchronize organisations with harrie-4 / frontend
        Post(CreateOrganisationJob, error_queue, unsynched_organisation_jobs, frontend_synced_organisation_jobs),
        # Set synchronized organisations in database
        DatabaseUpdateWriter(CreateOrganisationJob, error_queue, frontend_synced_organisation_jobs),
        # Update Organisations
        # Read unsynchronized organisations from database
        DatabaseReader(UpdateOrganisationJob, error_queue, unsynched_update_organisation_jobs),
        # Synchronize organisations with harrie-4 / frontend
        Post(
            UpdateOrganisationJob, error_queue, unsynched_update_organisation_jobs, frontend_updated_organisation_jobs
        ),
        # Set synchronized organisations in database
        DatabaseUpdateWriter(UpdateOrganisationJob, error_queue, frontend_updated_organisation_jobs),
        # Activate / Deactivate administrators jobs
        DatabaseReader(ActivateAdminJob, error_queue, activate_admin_jobs),
        Post(ActivateAdminJob, error_queue, activate_admin_jobs, frontend_activate_admin_jobs),
        DatabaseWriter(ActivateAdminJob, error_queue, frontend_activate_admin_jobs, resolved_activate_admin_jobs),
        DatabaseUpdateWriter(ActivateAdminJob, error_queue, resolved_activate_admin_jobs),
        DatabaseReader(DeactivateAdminJob, error_queue, deactivate_admin_jobs),
        Post(DeactivateAdminJob, error_queue, deactivate_admin_jobs, frontend_deactivate_admin_jobs),
        DatabaseWriter(DeactivateAdminJob, error_queue, frontend_deactivate_admin_jobs, resolved_deactivate_admin_jobs),
        DatabaseUpdateWriter(DeactivateAdminJob, error_queue, resolved_deactivate_admin_jobs),
        # Sync frontend account jobs
        SimpleGet(AccountJobSyncRequest, error_queue, unsynced_account_jobs),
        DatabaseWriter(AccountJobSyncRequest, error_queue, unsynced_account_jobs, written_account_jobs),
        Post(AccountJobSyncRequest, error_queue, written_account_jobs),
        # Mark jobs as failed
        ErrorHandler(error_queue),
    ]


def start(stream_args: list = None):  # pylint: disable=unused-argument
    threads = create_threads()
    threads = {t.name: (t, t.__initargs__) for t in threads}  # pylint: disable=no-member
    stream = Stream(threads)
    stream.run()
    return stream
