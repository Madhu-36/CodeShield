# Merkle ledger binding hook
def bind_attestation_to_merkle(merkle_block, attestation_sig):
    merkle_block['attestation'] = attestation_sig
