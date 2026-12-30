# the phone side for run.sh: usb-signaller (built from the folder given as "signaller"), firewall and SSH as on the phone
FROM alpine:edge
RUN apk add --no-cache cargo eudev eudev-libs eudev-dev dbus kmod python3 nftables openssh-server-pam openssh-client iproute2 zstd
COPY --from=signaller . /src
RUN cd /src && cargo build --release --locked && install -m755 target/release/usb-signaller /usr/bin/ && install -Dm644 com.meego.usb_moded.conf /usr/share/dbus-1/system.d/com.meego.usb_moded.conf \
 && rm -rf /src /root/.cargo && apk del cargo eudev-dev
