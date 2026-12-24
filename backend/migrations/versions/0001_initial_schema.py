"""Create the initial PostgreSQL schema."""

from alembic import op

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute('\nCREATE TABLE knowledge_documents (\n\tid UUID NOT NULL, \n\tjurisdiction VARCHAR(20) NOT NULL, \n\tissuer VARCHAR(200) NOT NULL, \n\tnorm_type VARCHAR(100) NOT NULL, \n\tnorm_identifier VARCHAR(200) NOT NULL, \n\ttitle VARCHAR(500) NOT NULL, \n\tcanonical_url VARCHAR(1000) NOT NULL, \n\tstatus VARCHAR(9) NOT NULL, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id)\n)\n\n')
    op.execute('\nCREATE TABLE organizations (\n\tid UUID NOT NULL, \n\tname VARCHAR(200) NOT NULL, \n\tslug VARCHAR(200) NOT NULL, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id), \n\tUNIQUE (slug)\n)\n\n')
    op.execute('\nCREATE TABLE users (\n\tid UUID NOT NULL, \n\temail VARCHAR(320) NOT NULL, \n\thashed_password VARCHAR(1024) NOT NULL, \n\tis_active BOOLEAN NOT NULL, \n\tis_superuser BOOLEAN NOT NULL, \n\tis_verified BOOLEAN NOT NULL, \n\tPRIMARY KEY (id)\n)\n\n')
    op.execute('\nCREATE TABLE contracts (\n\tid UUID NOT NULL, \n\torganization_id UUID NOT NULL, \n\tcreated_by_id UUID NOT NULL, \n\ttitle VARCHAR(300) NOT NULL, \n\tstatus VARCHAR(10) NOT NULL, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(organization_id) REFERENCES organizations (id) ON DELETE CASCADE, \n\tFOREIGN KEY(created_by_id) REFERENCES users (id) ON DELETE CASCADE\n)\n\n')
    op.execute('\nCREATE TABLE knowledge_versions (\n\tid UUID NOT NULL, \n\tknowledge_document_id UUID NOT NULL, \n\tversion_label VARCHAR(100) NOT NULL, \n\tpublication_date DATE NOT NULL, \n\teffective_from DATE NOT NULL, \n\teffective_to DATE, \n\tsource_checksum VARCHAR(64) NOT NULL, \n\tstatus VARCHAR(9) NOT NULL, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id), \n\tCONSTRAINT uq_knowledge_version UNIQUE (knowledge_document_id, version_label), \n\tFOREIGN KEY(knowledge_document_id) REFERENCES knowledge_documents (id) ON DELETE CASCADE\n)\n\n')
    op.execute('\nCREATE TABLE memberships (\n\tid UUID NOT NULL, \n\torganization_id UUID NOT NULL, \n\tuser_id UUID NOT NULL, \n\trole VARCHAR(6) NOT NULL, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id), \n\tCONSTRAINT uq_membership_org_user UNIQUE (organization_id, user_id), \n\tFOREIGN KEY(organization_id) REFERENCES organizations (id) ON DELETE CASCADE, \n\tFOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE\n)\n\n')
    op.execute('\nCREATE TABLE contract_analyses (\n\tid UUID NOT NULL, \n\torganization_id UUID NOT NULL, \n\tcontract_id UUID NOT NULL, \n\tcreated_by_id UUID NOT NULL, \n\tstatus VARCHAR(12) NOT NULL, \n\tprompt_version VARCHAR(50) NOT NULL, \n\tdisclaimer TEXT NOT NULL, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(organization_id) REFERENCES organizations (id) ON DELETE CASCADE, \n\tFOREIGN KEY(contract_id) REFERENCES contracts (id) ON DELETE CASCADE, \n\tFOREIGN KEY(created_by_id) REFERENCES users (id) ON DELETE CASCADE\n)\n\n')
    op.execute('\nCREATE TABLE documents (\n\tid UUID NOT NULL, \n\torganization_id UUID NOT NULL, \n\tcontract_id UUID NOT NULL, \n\tuploaded_by_id UUID NOT NULL, \n\toriginal_filename VARCHAR(255) NOT NULL, \n\tcontent_type VARCHAR(100) NOT NULL, \n\tbyte_size INTEGER NOT NULL, \n\tsha256 VARCHAR(64) NOT NULL, \n\tstorage_key VARCHAR(500) NOT NULL, \n\tpage_count INTEGER, \n\tstatus VARCHAR(10) NOT NULL, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(organization_id) REFERENCES organizations (id) ON DELETE CASCADE, \n\tFOREIGN KEY(contract_id) REFERENCES contracts (id) ON DELETE CASCADE, \n\tFOREIGN KEY(uploaded_by_id) REFERENCES users (id) ON DELETE CASCADE, \n\tUNIQUE (storage_key)\n)\n\n')
    op.execute('\nCREATE TABLE knowledge_chunks (\n\tid UUID NOT NULL, \n\tknowledge_document_id UUID NOT NULL, \n\tknowledge_version_id UUID NOT NULL, \n\tchunk_index INTEGER NOT NULL, \n\ttext TEXT NOT NULL, \n\tarticle_label VARCHAR(200), \n\tcategory VARCHAR(100), \n\tlexical_text TEXT NOT NULL, \n\tembedding_status VARCHAR(20) NOT NULL, \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(knowledge_document_id) REFERENCES knowledge_documents (id) ON DELETE CASCADE, \n\tFOREIGN KEY(knowledge_version_id) REFERENCES knowledge_versions (id) ON DELETE CASCADE\n)\n\n')
    op.execute('\nCREATE TABLE document_pages (\n\tid UUID NOT NULL, \n\torganization_id UUID NOT NULL, \n\tcontract_id UUID NOT NULL, \n\tdocument_id UUID NOT NULL, \n\tpage_number INTEGER NOT NULL, \n\ttext TEXT NOT NULL, \n\textraction_method VARCHAR(20) NOT NULL, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id), \n\tCONSTRAINT uq_document_page_number UNIQUE (document_id, page_number), \n\tFOREIGN KEY(organization_id) REFERENCES organizations (id) ON DELETE CASCADE, \n\tFOREIGN KEY(contract_id) REFERENCES contracts (id) ON DELETE CASCADE, \n\tFOREIGN KEY(document_id) REFERENCES documents (id) ON DELETE CASCADE\n)\n\n')
    op.execute('\nCREATE TABLE processing_jobs (\n\tid UUID NOT NULL, \n\torganization_id UUID NOT NULL, \n\tanalysis_id UUID, \n\ttask_name VARCHAR(100) NOT NULL, \n\tpayload_json TEXT NOT NULL, \n\tstatus VARCHAR(9) NOT NULL, \n\tattempts INTEGER NOT NULL, \n\tmax_attempts INTEGER NOT NULL, \n\tlast_error TEXT, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(organization_id) REFERENCES organizations (id) ON DELETE CASCADE, \n\tFOREIGN KEY(analysis_id) REFERENCES contract_analyses (id) ON DELETE CASCADE\n)\n\n')
    op.execute('\nCREATE TABLE contract_clauses (\n\tid UUID NOT NULL, \n\torganization_id UUID NOT NULL, \n\tanalysis_id UUID NOT NULL, \n\tdocument_page_id UUID, \n\tpage_number INTEGER NOT NULL, \n\ttext TEXT NOT NULL, \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(organization_id) REFERENCES organizations (id) ON DELETE CASCADE, \n\tFOREIGN KEY(analysis_id) REFERENCES contract_analyses (id) ON DELETE CASCADE, \n\tFOREIGN KEY(document_page_id) REFERENCES document_pages (id) ON DELETE SET NULL\n)\n\n')
    op.execute('\nCREATE TABLE clause_risks (\n\tid UUID NOT NULL, \n\torganization_id UUID NOT NULL, \n\tanalysis_id UUID NOT NULL, \n\tclause_id UUID NOT NULL, \n\tcategory VARCHAR(100) NOT NULL, \n\tdescription TEXT NOT NULL, \n\trisk_level VARCHAR(8) NOT NULL, \n\tstatus VARCHAR(21) NOT NULL, \n\tconfidence FLOAT NOT NULL, \n\treview_required BOOLEAN NOT NULL, \n\tsuggestion TEXT NOT NULL, \n\tlegal_references_json TEXT NOT NULL, \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(organization_id) REFERENCES organizations (id) ON DELETE CASCADE, \n\tFOREIGN KEY(analysis_id) REFERENCES contract_analyses (id) ON DELETE CASCADE, \n\tFOREIGN KEY(clause_id) REFERENCES contract_clauses (id) ON DELETE CASCADE\n)\n\n')
    op.execute('CREATE INDEX ix_knowledge_documents_jurisdiction ON knowledge_documents (jurisdiction)')
    op.execute('CREATE UNIQUE INDEX ix_users_email ON users (email)')
    op.execute('CREATE INDEX ix_contracts_created_by_id ON contracts (created_by_id)')
    op.execute('CREATE INDEX ix_contracts_organization_id ON contracts (organization_id)')
    op.execute('CREATE INDEX ix_knowledge_versions_knowledge_document_id ON knowledge_versions (knowledge_document_id)')
    op.execute('CREATE INDEX ix_memberships_organization_id ON memberships (organization_id)')
    op.execute('CREATE INDEX ix_memberships_user_id ON memberships (user_id)')
    op.execute('CREATE INDEX ix_contract_analyses_contract_id ON contract_analyses (contract_id)')
    op.execute('CREATE INDEX ix_contract_analyses_created_by_id ON contract_analyses (created_by_id)')
    op.execute('CREATE INDEX ix_contract_analyses_organization_id ON contract_analyses (organization_id)')
    op.execute('CREATE INDEX ix_documents_contract_id ON documents (contract_id)')
    op.execute('CREATE INDEX ix_documents_organization_id ON documents (organization_id)')
    op.execute('CREATE INDEX ix_documents_sha256 ON documents (sha256)')
    op.execute('CREATE INDEX ix_documents_uploaded_by_id ON documents (uploaded_by_id)')
    op.execute('CREATE INDEX ix_knowledge_chunks_knowledge_document_id ON knowledge_chunks (knowledge_document_id)')
    op.execute('CREATE INDEX ix_knowledge_chunks_knowledge_version_id ON knowledge_chunks (knowledge_version_id)')
    op.execute('CREATE INDEX ix_document_pages_contract_id ON document_pages (contract_id)')
    op.execute('CREATE INDEX ix_document_pages_document_id ON document_pages (document_id)')
    op.execute('CREATE INDEX ix_document_pages_organization_id ON document_pages (organization_id)')
    op.execute('CREATE INDEX ix_processing_jobs_analysis_id ON processing_jobs (analysis_id)')
    op.execute('CREATE INDEX ix_processing_jobs_organization_id ON processing_jobs (organization_id)')
    op.execute('CREATE INDEX ix_processing_jobs_status ON processing_jobs (status)')
    op.execute('CREATE INDEX ix_processing_jobs_task_name ON processing_jobs (task_name)')
    op.execute('CREATE INDEX ix_contract_clauses_analysis_id ON contract_clauses (analysis_id)')
    op.execute('CREATE INDEX ix_contract_clauses_organization_id ON contract_clauses (organization_id)')
    op.execute('CREATE INDEX ix_clause_risks_analysis_id ON clause_risks (analysis_id)')
    op.execute('CREATE INDEX ix_clause_risks_clause_id ON clause_risks (clause_id)')
    op.execute('CREATE INDEX ix_clause_risks_organization_id ON clause_risks (organization_id)')


def downgrade() -> None:
    raise RuntimeError("The initial production schema must not be dropped.")
